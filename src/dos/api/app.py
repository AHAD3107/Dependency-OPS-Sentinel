from fastapi import FastAPI, HTTPException, Depends, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import uvicorn
import logging
import os
import asyncio
import json
from datetime import datetime

from dos.core.analyzer import DependencyGraphAnalyzer, ImpactAnalyzer, TemporalAnalyzer
from dos.ingestion.data_ingestor import DataIngestionManager
from dos.config import get_config, Config
from dos.core.alerting import AlertManager, create_notifier

# Load configuration
try:
    config = get_config()
except Exception as e:
    print(f"Error loading configuration: {e}")
    print("Using default configuration")
    from dos.config import Config
    config = Config()

# Configure logging
logging.basicConfig(
    level=getattr(logging, config.app.log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

logger.info(f"Starting DOS API in {config.app.environment} mode")
logger.info(f"Configuration loaded from: {config}")

app = FastAPI(
    title=config.openapi.title,
    description=config.openapi.description,
    version=config.openapi.version,
    debug=config.app.debug
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: Configure from config in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize core components
# Get analyzer configuration from config
analyzer_config = config.ml_models.analyzer

logger.info(f"Initializing analyzers with num_nodes={analyzer_config.num_nodes}, input_dim={analyzer_config.input_dim}")

analyzer = DependencyGraphAnalyzer(
    num_nodes=analyzer_config.num_nodes,
    input_dim=analyzer_config.input_dim,
    hidden_dim=analyzer_config.hidden_dim,
    window_size=analyzer_config.window_size,
    use_specialized_gat=analyzer_config.use_specialized_gat
)
impact_analyzer = ImpactAnalyzer()

# Note: DependencyGraphAnalyzer already contains a TemporalAnalyzer internally
# This standalone instance is for direct temporal analysis if needed
temporal_analyzer = TemporalAnalyzer(
    input_dim=analyzer_config.input_dim,
    hidden_dim=analyzer_config.hidden_dim // 2  # Use half the hidden dim for standalone analyzer
)

# Initialize data ingestion manager
ingestion_config = {
    'kubernetes': {
        'enabled': config.kubernetes.enabled,
        'namespace': config.kubernetes.namespaces[0] if config.kubernetes.namespaces else 'default',
        'in_cluster': config.kubernetes.in_cluster,
        'config_file': config.kubernetes.config_file
    },
    'cloud_metrics': {
        'enabled': config.cloud_metrics.enabled,
        'provider': config.cloud_metrics.provider,
        'regions': config.cloud_metrics.regions
    }
}

data_manager = DataIngestionManager(ingestion_config)

# Initialize Alert Manager
alert_manager = AlertManager(
    suppression_window=300,  # 5 minutes
    dedupe_window=60  # 1 minute
)

# Register notification channels if configured
if config.alerting.enabled:
    logger.info("Alerting is enabled, registering notification channels")
    
    # Register email notifier if configured
    try:
        email_config = {
            'smtp_host': os.getenv('SMTP_HOST', 'smtp.example.com'),
            'smtp_port': int(os.getenv('SMTP_PORT', 587)),
            'smtp_user': os.getenv('SMTP_USER', ''),
            'smtp_password': os.getenv('SMTP_PASSWORD', ''),
            'from_email': os.getenv('SMTP_FROM', 'dos-alerts@example.com'),
            'to_emails': os.getenv('SMTP_TO', 'team@example.com').split(','),
            'use_tls': True
        }
        
        if email_config['smtp_user'] and email_config['smtp_password']:
            email_notifier = create_notifier('email', email_config)
            alert_manager.register_notification_channel('email', email_notifier.send)
            logger.info("Email notifications registered")
        else:
            logger.warning("Email credentials not configured, skipping email notifications")
    except Exception as e:
        logger.error(f"Failed to register email notifier: {e}")
else:
    logger.info("Alerting is disabled")

# Models
class HealthCheckResponse(BaseModel):
    status: str
    version: str
    timestamp: str

class AnalysisRequest(BaseModel):
    component_id: str
    metrics: Dict[str, Any]
    metadata: Optional[Dict[str, Any]] = None

class AnalysisResponse(BaseModel):
    component_id: str
    anomaly_score: float
    root_cause_confidence: float
    severity: str
    recommendations: List[str]
    timestamp: str

# Routes
@app.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "version": "0.1.0",
        "timestamp": datetime.utcnow().isoformat()
    }

@app.post("/analyze", response_model=AnalysisResponse)
async def analyze_component(request: AnalysisRequest):
    """
    Analyze a component's metrics and return anomaly detection results.
    """
    try:
        # In a real implementation, we would process the metrics with our models
        # For now, we'll return mock responses
        
        # Mock analysis (replace with actual model inference)
        anomaly_score = 0.85  # Example score from 0-1
        root_cause_confidence = 0.75  # Example confidence score
        
        # Get impact analysis
        impact = impact_analyzer.analyze_impact(
            anomaly_scores=[anomaly_score],
            root_cause_probs=[root_cause_confidence],
            metadata=request.metadata or {}
        )
        
        # Create alert if severity is high or critical
        if impact['severity'] in ['high', 'critical'] and config.alerting.enabled:
            alert = alert_manager.add_alert(
                name=f"Anomaly detected in {request.component_id}",
                severity=impact['severity'],
                message=f"Anomaly score: {anomaly_score:.2f}, Root cause confidence: {root_cause_confidence:.2f}",
                metadata={
                    'component_id': request.component_id,
                    'anomaly_score': anomaly_score,
                    'root_cause_confidence': root_cause_confidence,
                    'recommendations': impact['recommendations'],
                    **(request.metadata or {})
                },
                dedupe_key=f"{request.component_id}-{impact['severity']}"
            )
            if alert:
                logger.info(f"Alert created: {alert.id} for component {request.component_id}")
        
        return {
            "component_id": request.component_id,
            "anomaly_score": anomaly_score,
            "root_cause_confidence": root_cause_confidence,
            "severity": impact['severity'],
            "recommendations": impact['recommendations'],
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error in analysis: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/collect-metrics")
async def collect_metrics():
    """
    Collect metrics from all configured data sources.
    """
    try:
        metrics = await data_manager.collect_data()
        return {"status": "success", "data": metrics}
    except Exception as e:
        logger.error(f"Error collecting metrics: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass

manager = ConnectionManager()

@app.websocket("/ws/metrics")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time metrics streaming."""
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive and wait for messages
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)

@app.post("/broadcast")
async def broadcast_metrics(data: dict):
    """Broadcast metrics to all connected WebSocket clients."""
    await manager.broadcast(data)
    return {"status": "broadcasted"}

@app.get("/", response_class=HTMLResponse)
async def get_dashboard():
    """Serve the live monitoring dashboard."""
    html_content = """
<!DOCTYPE html>
<html>
<head>
    <title>DOS - Live Monitoring Dashboard</title>
    <meta charset="utf-8">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: #fff;
            padding: 20px;
            min-height: 100vh;
        }
        .header {
            text-align: center;
            margin-bottom: 30px;
            padding: 20px;
            background: rgba(255,255,255,0.1);
            border-radius: 10px;
            backdrop-filter: blur(10px);
        }
        .header h1 { font-size: 2.5em; margin-bottom: 10px; }
        .status { 
            display: inline-block;
            padding: 5px 15px;
            border-radius: 20px;
            font-size: 0.9em;
            font-weight: bold;
        }
        .status.connected { background: #10b981; }
        .status.disconnected { background: #ef4444; }
        
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 20px;
        }
        .card {
            background: rgba(255,255,255,0.15);
            border-radius: 10px;
            padding: 20px;
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255,255,255,0.2);
            transition: transform 0.2s;
        }
        .card:hover { transform: translateY(-5px); }
        .card h3 { margin-bottom: 15px; font-size: 1.2em; }
        
        .metric {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin: 10px 0;
            padding: 10px;
            background: rgba(0,0,0,0.2);
            border-radius: 5px;
        }
        .metric-label { font-weight: 500; }
        .metric-value {
            font-size: 1.3em;
            font-weight: bold;
        }
        
        .health-indicator {
            width: 12px;
            height: 12px;
            border-radius: 50%;
            display: inline-block;
            margin-right: 8px;
            animation: pulse 2s infinite;
        }
        .health-healthy { background: #10b981; }
        .health-degraded { background: #f59e0b; }
        .health-critical { background: #ef4444; }
        
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        
        .logs {
            background: rgba(0,0,0,0.3);
            border-radius: 10px;
            padding: 20px;
            max-height: 400px;
            overflow-y: auto;
            font-family: 'Courier New', monospace;
            font-size: 0.9em;
        }
        .log-entry {
            padding: 8px;
            margin: 5px 0;
            border-left: 3px solid #667eea;
            background: rgba(255,255,255,0.05);
            border-radius: 3px;
        }
        .log-entry.incident { border-left-color: #ef4444; }
        .log-entry.warning { border-left-color: #f59e0b; }
        .log-entry.success { border-left-color: #10b981; }
        
        .timestamp { color: #9ca3af; font-size: 0.85em; }
        
        .progress-bar {
            width: 100%;
            height: 8px;
            background: rgba(0,0,0,0.3);
            border-radius: 4px;
            overflow: hidden;
            margin-top: 5px;
        }
        .progress-fill {
            height: 100%;
            background: linear-gradient(90deg, #10b981, #3b82f6);
            transition: width 0.3s ease;
        }
        
        .alert-banner {
            background: #ef4444;
            padding: 15px;
            border-radius: 10px;
            margin-bottom: 20px;
            display: none;
            animation: slideIn 0.3s ease;
        }
        .alert-banner.show { display: block; }
        
        @keyframes slideIn {
            from { transform: translateY(-20px); opacity: 0; }
            to { transform: translateY(0); opacity: 1; }
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🚀 Dependency OPS Sentinel</h1>
        <p>Real-time Monitoring Dashboard</p>
        <div style="margin-top: 10px;">
            <span class="status disconnected" id="connectionStatus">Connecting...</span>
        </div>
    </div>
    
    <div class="alert-banner" id="alertBanner">
        <strong>⚠️ Active Incident:</strong> <span id="alertMessage"></span>
    </div>
    
    <div class="grid" id="servicesGrid"></div>
    
    <div class="card">
        <h3>📊 System Logs</h3>
        <div class="logs" id="logsContainer">
            <div class="log-entry">
                <span class="timestamp">[Waiting for data...]</span>
                <span>Connecting to simulation...</span>
            </div>
        </div>
    </div>

    <script>
        let ws;
        let reconnectInterval;
        
        function connect() {
            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            ws = new WebSocket(`${protocol}//${window.location.host}/ws/metrics`);
            
            ws.onopen = () => {
                console.log('WebSocket connected');
                document.getElementById('connectionStatus').textContent = 'Connected';
                document.getElementById('connectionStatus').className = 'status connected';
                clearInterval(reconnectInterval);
            };
            
            ws.onmessage = (event) => {
                const data = JSON.parse(event.data);
                updateDashboard(data);
            };
            
            ws.onclose = () => {
                console.log('WebSocket disconnected');
                document.getElementById('connectionStatus').textContent = 'Disconnected';
                document.getElementById('connectionStatus').className = 'status disconnected';
                reconnectInterval = setInterval(connect, 3000);
            };
            
            ws.onerror = (error) => {
                console.error('WebSocket error:', error);
            };
        }
        
        function updateDashboard(data) {
            if (data.type === 'metrics') {
                updateServices(data.services);
            } else if (data.type === 'log') {
                addLog(data.message, data.level);
            } else if (data.type === 'incident') {
                showIncident(data.incident);
            }
        }
        
        function updateServices(services) {
            const grid = document.getElementById('servicesGrid');
            grid.innerHTML = '';
            
            for (const [name, metrics] of Object.entries(services)) {
                const card = document.createElement('div');
                card.className = 'card';
                
                const health = getHealthStatus(metrics);
                
                card.innerHTML = `
                    <h3>
                        <span class="health-indicator health-${health}"></span>
                        ${name}
                    </h3>
                    <div class="metric">
                        <span class="metric-label">CPU Usage</span>
                        <span class="metric-value">${metrics.cpu_usage?.toFixed(1) || 0}%</span>
                    </div>
                    <div class="progress-bar">
                        <div class="progress-fill" style="width: ${metrics.cpu_usage || 0}%"></div>
                    </div>
                    
                    <div class="metric">
                        <span class="metric-label">Memory</span>
                        <span class="metric-value">${metrics.memory_usage?.toFixed(1) || 0}%</span>
                    </div>
                    <div class="progress-bar">
                        <div class="progress-fill" style="width: ${metrics.memory_usage || 0}%"></div>
                    </div>
                    
                    <div class="metric">
                        <span class="metric-label">Latency</span>
                        <span class="metric-value">${metrics.latency?.toFixed(0) || 0}ms</span>
                    </div>
                    
                    <div class="metric">
                        <span class="metric-label">Error Rate</span>
                        <span class="metric-value">${metrics.error_rate?.toFixed(2) || 0}%</span>
                    </div>
                `;
                
                grid.appendChild(card);
            }
        }
        
        function getHealthStatus(metrics) {
            if (metrics.cpu_usage > 80 || metrics.memory_usage > 80 || metrics.error_rate > 5) {
                return 'critical';
            } else if (metrics.cpu_usage > 60 || metrics.memory_usage > 60 || metrics.error_rate > 2) {
                return 'degraded';
            }
            return 'healthy';
        }
        
        function addLog(message, level = 'info') {
            const container = document.getElementById('logsContainer');
            const entry = document.createElement('div');
            entry.className = `log-entry ${level}`;
            
            const timestamp = new Date().toLocaleTimeString();
            entry.innerHTML = `
                <span class="timestamp">[${timestamp}]</span>
                <span>${message}</span>
            `;
            
            container.insertBefore(entry, container.firstChild);
            
            // Keep only last 50 logs
            while (container.children.length > 50) {
                container.removeChild(container.lastChild);
            }
        }
        
        function showIncident(incident) {
            const banner = document.getElementById('alertBanner');
            const message = document.getElementById('alertMessage');
            message.textContent = `${incident.type} in ${incident.service} - Duration: ${incident.duration}s`;
            banner.classList.add('show');
            
            setTimeout(() => {
                banner.classList.remove('show');
            }, 10000);
        }
        
        // Connect on load
        connect();
    </script>
</body>
</html>
    """
    return HTMLResponse(content=html_content)

if __name__ == "__main__":
    uvicorn.run(
        "dos.api.app:app",
        host=config.app.host,
        port=config.app.port,
        reload=config.app.debug,
        workers=1 if config.app.debug else config.app.workers
    )
