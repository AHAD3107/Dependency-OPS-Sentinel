import asyncio
import json
import logging
import os
import secrets
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Security, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.security import APIKeyHeader
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Dashboard pages ship inside the package so they work from any install
WEB_DIR = Path(__file__).resolve().parent.parent / "web"

from dos_sentinel import __version__
from dos_sentinel.config import Config, get_config
from dos_sentinel.core.alerting import AlertManager, create_notifier
from dos_sentinel.core.analyzer import DependencyGraphAnalyzer, ImpactAnalyzer, TemporalAnalyzer
from dos_sentinel.ingestion.data_ingestor import DataIngestionManager

# Load configuration
try:
    config = get_config()
except Exception as e:
    print(f"Error loading configuration: {e}")
    print("Using default configuration")
    from dos_sentinel.config import Config

    config = Config()

# Configure logging
logging.basicConfig(
    level=getattr(logging, config.app.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

logger.info(f"Starting DOS API in {config.app.environment} mode")
logger.info(
    f"Auth {'enabled' if config.auth.enabled else 'DISABLED'}; "
    f"CORS origins: {config.app.cors_origins}; "
    f"auto-remediation {'ENABLED' if config.features.enable_auto_remediation else 'disabled'}"
)

# Refuse to start a production deployment with unsafe settings
if config.app.environment == "production":
    _problems = config.security_problems()
    if _problems:
        raise RuntimeError(
            "Refusing to start in production with unsafe configuration:\n  - "
            + "\n  - ".join(_problems)
        )
elif config.auth.enabled and not config.auth.api_key:
    raise RuntimeError("auth.enabled is true but no API key is set (set AUTH_API_KEY)")
elif not config.auth.enabled:
    logger.warning(
        "API authentication is disabled. Write endpoints are open to anyone who can reach "
        "this server. Keep it bound to localhost, or set AUTH_ENABLED=true and AUTH_API_KEY."
    )

app = FastAPI(
    title=config.openapi.title,
    description=config.openapi.description,
    version=__version__,
    debug=config.app.debug,
)

# CORS: only the configured origins may call the API from a browser
_cors_wildcard = "*" in config.app.cors_origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.app.cors_origins,
    allow_credentials=not _cors_wildcard,  # browsers reject credentials with a wildcard
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-API-Key"],
)

# API key authentication for write / data-collection endpoints
_api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def require_api_key(api_key: Optional[str] = Security(_api_key_header)) -> None:
    """Reject the request unless auth is disabled or a valid X-API-Key header is sent."""
    if not config.auth.enabled:
        return
    if not api_key or not secrets.compare_digest(api_key, config.auth.api_key or ""):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


# Initialize core components
# Get analyzer configuration from config
analyzer_config = config.ml_models.analyzer

logger.info(
    f"Initializing analyzers with num_nodes={analyzer_config.num_nodes}, input_dim={analyzer_config.input_dim}"
)


def _load_analyzer() -> tuple:
    """
    Load a trained analyzer from ``ml_models.anomaly_detection.model_path`` if the file
    exists (create one with ``scripts/train_analyzer.py``); otherwise build an untrained
    one from ``ml_models.analyzer``. Returns ``(analyzer, trained)``.
    """
    model_path = Path(config.ml_models.anomaly_detection.model_path)
    if model_path.is_file():
        try:
            from dos_sentinel.core.training import load_checkpoint

            loaded, info = load_checkpoint(
                model_path, auto_remediate=config.features.enable_auto_remediation
            )
            logger.info(f"Loaded trained analyzer from {model_path} ({info['metrics']})")
            return loaded, True
        except Exception as e:  # a bad checkpoint should not stop the API
            logger.error(f"Could not load {model_path}: {e}; using an untrained analyzer")
    else:
        logger.warning(
            f"No trained model at {model_path}: anomaly scores are not meaningful. "
            "Train one with `python scripts/train_analyzer.py`."
        )
    untrained = DependencyGraphAnalyzer(
        num_nodes=analyzer_config.num_nodes,
        input_dim=analyzer_config.input_dim,
        hidden_dim=analyzer_config.hidden_dim,
        window_size=analyzer_config.window_size,
        use_specialized_gat=analyzer_config.use_specialized_gat,
        auto_remediate=config.features.enable_auto_remediation,
    )
    return untrained, False


analyzer, analyzer_trained = _load_analyzer()
impact_analyzer = ImpactAnalyzer()

# Note: DependencyGraphAnalyzer already contains a TemporalAnalyzer internally
# This standalone instance is for direct temporal analysis if needed
temporal_analyzer = TemporalAnalyzer(
    input_dim=analyzer_config.input_dim,
    hidden_dim=analyzer_config.hidden_dim // 2,  # Use half the hidden dim for standalone analyzer
)

# Initialize data ingestion manager
ingestion_config = {
    "kubernetes": {
        "enabled": config.kubernetes.enabled,
        "namespace": config.kubernetes.namespaces[0] if config.kubernetes.namespaces else "default",
        "in_cluster": config.kubernetes.in_cluster,
        "config_file": config.kubernetes.config_file,
    },
    "cloud_metrics": {
        "enabled": config.cloud_metrics.enabled,
        "provider": config.cloud_metrics.provider,
        "regions": config.cloud_metrics.regions,
    },
}

data_manager = DataIngestionManager(ingestion_config)

# Initialize Alert Manager
alert_manager = AlertManager(suppression_window=300, dedupe_window=60)  # 5 minutes  # 1 minute

# Register notification channels if configured
if config.alerting.enabled:
    logger.info("Alerting is enabled, registering notification channels")

    # Register email notifier if configured
    try:
        email_config = {
            "smtp_host": os.getenv("SMTP_HOST", "smtp.example.com"),
            "smtp_port": int(os.getenv("SMTP_PORT", 587)),
            "smtp_user": os.getenv("SMTP_USER", ""),
            "smtp_password": os.getenv("SMTP_PASSWORD", ""),
            "from_email": os.getenv("SMTP_FROM", "dos-alerts@example.com"),
            "to_emails": os.getenv("SMTP_TO", "team@example.com").split(","),
            "use_tls": True,
        }

        if email_config["smtp_user"] and email_config["smtp_password"]:
            email_notifier = create_notifier("email", email_config)
            alert_manager.register_notification_channel("email", email_notifier.send)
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
    model_trained: bool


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
        "version": __version__,
        "timestamp": datetime.utcnow().isoformat(),
        "model_trained": analyzer_trained,
    }


@app.post("/analyze", response_model=AnalysisResponse, dependencies=[Depends(require_api_key)])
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
            metadata=request.metadata or {},
        )

        # Create alert if severity is high or critical
        if impact["severity"] in ["high", "critical"] and config.alerting.enabled:
            alert = alert_manager.add_alert(
                name=f"Anomaly detected in {request.component_id}",
                severity=impact["severity"],
                message=f"Anomaly score: {anomaly_score:.2f}, Root cause confidence: {root_cause_confidence:.2f}",
                metadata={
                    "component_id": request.component_id,
                    "anomaly_score": anomaly_score,
                    "root_cause_confidence": root_cause_confidence,
                    "recommendations": impact["recommendations"],
                    **(request.metadata or {}),
                },
                dedupe_key=f"{request.component_id}-{impact['severity']}",
            )
            if alert:
                logger.info(f"Alert created: {alert.id} for component {request.component_id}")

        return {
            "component_id": request.component_id,
            "anomaly_score": anomaly_score,
            "root_cause_confidence": root_cause_confidence,
            "severity": impact["severity"],
            "recommendations": impact["recommendations"],
            "timestamp": datetime.utcnow().isoformat(),
        }

    except Exception as e:
        logger.error(f"Error in analysis: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Analysis failed; see server logs")


@app.get("/collect-metrics", dependencies=[Depends(require_api_key)])
async def collect_metrics():
    """
    Collect metrics from all configured data sources.
    """
    try:
        metrics = await data_manager.collect_data()
        return {"status": "success", "data": metrics}
    except Exception as e:
        logger.error(f"Error collecting metrics: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Metric collection failed; see server logs")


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


@app.post("/broadcast", dependencies=[Depends(require_api_key)])
async def broadcast_metrics(data: dict):
    """Broadcast metrics to all connected WebSocket clients."""
    await manager.broadcast(data)
    return {"status": "broadcasted"}


@app.get("/", response_class=HTMLResponse)
async def get_dashboard():
    """Serve the live monitoring dashboard (service health, incidents, and signal charts)."""
    dashboard = WEB_DIR / "dashboard.html"
    if not dashboard.exists():
        raise HTTPException(status_code=404, detail="dashboard.html not found")
    return FileResponse(dashboard)


@app.get("/performance", response_class=HTMLResponse)
async def get_performance_dashboard():
    """Serve the live per-signal performance charts dashboard."""
    chart_page = WEB_DIR / "performance_dashboard.html"
    if not chart_page.exists():
        raise HTTPException(status_code=404, detail="performance_dashboard.html not found")
    return FileResponse(chart_page)


if __name__ == "__main__":
    uvicorn.run(
        "dos_sentinel.api.app:app",
        host=config.app.host,
        port=config.app.port,
        reload=config.app.debug,
        workers=1 if config.app.debug else config.app.workers,
    )
