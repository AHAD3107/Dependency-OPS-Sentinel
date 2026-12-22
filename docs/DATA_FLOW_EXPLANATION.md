# 📊 Data Flow Explanation - DOS Live Dashboard

## Overview

The data in your dashboard is **simulated/mock data** generated in real-time to demonstrate how the system would work with real microservices. Here's exactly where it comes from:

---

## 🔄 Complete Data Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                    DATA FLOW ARCHITECTURE                        │
└─────────────────────────────────────────────────────────────────┘

1. GENERATION          2. HTTP POST         3. WEBSOCKET         4. DISPLAY
   (Python)               (API)                (Browser)            (HTML)

┌──────────────┐      ┌──────────────┐      ┌──────────────┐    ┌──────────────┐
│  monitor_    │      │   FastAPI    │      │  WebSocket   │    │  dashboard   │
│  simulation  │─────>│   Server     │─────>│  Connection  │───>│    .html     │
│    .py       │ POST │              │ WS   │              │    │              │
└──────────────┘      └──────────────┘      └──────────────┘    └──────────────┘
      ↓                      ↓                      ↓                   ↓
  Generates            Receives &             Broadcasts          Renders
  Mock Data            Validates              to Browser          Live UI
```

---

## 1️⃣ Data Generation (simulations/monitor_simulation.py)

### Location: `simulations/monitor_simulation.py`

This script **generates fake/mock data** to simulate 11 microservices:

```python
class SimpleMonitor:
    def __init__(self):
        self.services = [
            "api-gateway",
            "user-service",
            "product-service",
            "order-service",
            "payment-service",
            "inventory-service",
            "notification-service",
            "analytics-service",
            "search-service",
            "database",
            "cache"
        ]
```

### What Data is Generated?

Every 2 seconds, for each service:

```python
def _init_metrics(self):
    return {
        "cpu_usage": random.uniform(20, 40),      # 20-40% CPU
        "memory_usage": random.uniform(30, 50),   # 30-50% Memory
        "latency": random.uniform(20, 100),       # 20-100ms latency
        "error_rate": random.uniform(0, 1)        # 0-1% errors
    }
```

### How Data Changes?

**Normal Operation:**
```python
# Small random variations
metrics["cpu_usage"] += random.uniform(-5, 5)
metrics["memory_usage"] += random.uniform(-3, 3)
metrics["latency"] += random.uniform(-10, 10)
metrics["error_rate"] += random.uniform(-0.5, 0.5)
```

**During Incidents:**
```python
if incident_type == "cpu_spike":
    metrics["cpu_usage"] = random.uniform(85, 95)  # Spike to 85-95%!

elif incident_type == "memory_leak":
    metrics["memory_usage"] += 2  # Gradual increase

elif incident_type == "network_latency":
    metrics["latency"] = random.uniform(500, 2000)  # Spike to 500-2000ms!

elif incident_type == "error_rate_increase":
    metrics["error_rate"] = random.uniform(15, 30)  # Spike to 15-30%!
```

---

## 2️⃣ Data Transmission (HTTP POST)

### Location: `simulations/monitor_simulation.py` → `src/dos_sentinel/api/app.py`

The monitor sends data via HTTP POST every 2 seconds:

```python
async def broadcast(self, data: Dict[str, Any]):
    """Send data to API server."""
    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"{self.api_url}/broadcast",  # POST to http://localhost:8000/broadcast
            json=data,
            timeout=aiohttp.ClientTimeout(total=1)
        ) as response:
            pass
```

### Data Format Sent:

```json
{
    "type": "metrics",
    "timestamp": "2025-10-25T19:46:52.123456",
    "services": {
        "api-gateway": {
            "cpu_usage": 35.2,
            "memory_usage": 42.1,
            "latency": 45.3,
            "error_rate": 0.5
        },
        "user-service": {
            "cpu_usage": 28.7,
            "memory_usage": 38.9,
            "latency": 62.1,
            "error_rate": 0.3
        },
        // ... 9 more services
    },
    "cycle": 42
}
```

---

## 3️⃣ Data Broadcasting (WebSocket)

### Location: `src/dos_sentinel/api/app.py`

The API server receives the HTTP POST and broadcasts via WebSocket:

```python
# Step 1: Receive HTTP POST
@app.post("/broadcast")
async def broadcast_metrics(data: dict):
    """Receive metrics from monitor."""
    await manager.broadcast(data)  # Send to all connected browsers
    return {"status": "broadcasted"}

# Step 2: Manage WebSocket connections
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def broadcast(self, message: dict):
        """Send to all connected browsers."""
        for connection in self.active_connections:
            try:
                await connection.send_json(message)  # Send JSON to browser
            except:
                pass

# Step 3: WebSocket endpoint
@app.websocket("/ws/metrics")
async def websocket_endpoint(websocket: WebSocket):
    """Browser connects here."""
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()  # Keep connection alive
    except WebSocketDisconnect:
        manager.disconnect(websocket)
```

---

## 4️⃣ Data Display (src/dos_sentinel/web/dashboard.html)

### Location: `src/dos_sentinel/web/dashboard.html`

The browser receives data via WebSocket and updates the UI:

```javascript
// Step 1: Connect to WebSocket
const ws = new WebSocket('ws://localhost:8000/ws/metrics');

// Step 2: Receive data
ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    updateDashboard(data);  // Update the UI
};

// Step 3: Update UI
function updateServices(services) {
    for (const [name, metrics] of Object.entries(services)) {
        // Create/update service card
        card.innerHTML = `
            <h3>${name}</h3>
            <div>CPU: ${metrics.cpu_usage.toFixed(1)}%</div>
            <div>Memory: ${metrics.memory_usage.toFixed(1)}%</div>
            <div>Latency: ${metrics.latency.toFixed(0)}ms</div>
            <div>Errors: ${metrics.error_rate.toFixed(2)}%</div>
        `;
    }
}
```

---

## 🎯 Summary: Where Does Data Come From?

| Component | Purpose | Data Source |
|-----------|---------|-------------|
| **simulations/monitor_simulation.py** | Generates mock data | `random.uniform()` - Python's random number generator |
| **FastAPI Server** | Routes data | Receives from monitor, broadcasts to browsers |
| **WebSocket** | Real-time channel | Pushes data to browser without page refresh |
| **src/dos_sentinel/web/dashboard.html** | Displays data | Receives via WebSocket, renders in browser |

---

## 🔍 Is This Real Data?

**No, it's simulated!** The data is:

✅ **Generated by Python** using random numbers
✅ **Realistic** - mimics real microservice behavior
✅ **Live** - updates every 2 seconds
✅ **Interactive** - incidents trigger randomly

### For Real Production Data:

You would replace `simulations/monitor_simulation.py` with real data sources:

```python
# Instead of random data:
metrics["cpu_usage"] = random.uniform(20, 40)

# You would collect from:
- Kubernetes API (kubectl top pods)
- Prometheus metrics
- AWS CloudWatch
- Application logs
- Database queries
```

---

## 🔄 Data Update Cycle

```
Every 2 seconds:

1. simulations/monitor_simulation.py generates new metrics
2. Sends HTTP POST to http://localhost:8000/broadcast
3. API server receives and validates
4. Broadcasts via WebSocket to all connected browsers
5. Browser receives JSON data
6. JavaScript updates the HTML elements
7. You see the changes instantly!
```

---

## 🎮 Try It Yourself

### See the data being generated:

```bash
# Terminal 1: Watch the API logs
python -m uvicorn dos_sentinel.api.app:app --reload

# Terminal 2: Watch the monitor output
python simulations/monitor_simulation.py --duration 5

# You'll see:
# [Cycle 1/150] 19:46:52 | ✅ 11/11 services healthy
# [Cycle 2/150] 19:46:54 | ✅ 11/11 services healthy
# 🚨 INCIDENT: cpu_spike in payment-service
```

### See the data in browser:

1. Open browser DevTools (F12)
2. Go to Network tab
3. Filter by "WS" (WebSocket)
4. Click on the WebSocket connection
5. See the JSON messages flowing in real-time!

---

## 📝 Key Takeaways

1. **Data is MOCK/SIMULATED** - not from real services
2. **Generated every 2 seconds** by simulations/monitor_simulation.py
3. **Sent via HTTP POST** to the API server
4. **Broadcast via WebSocket** to all connected browsers
5. **Displayed in real-time** in src/dos_sentinel/web/dashboard.html
6. **Incidents are random** - 10% chance per cycle
7. **For production**, replace with real data sources (Kubernetes, Prometheus, etc.)

---

## 🚀 Next Steps

To use **real data** instead of simulated:

1. **Kubernetes**: `simulations/demo_simulation.py` can point its chaos experiments at a real
   cluster, but its metrics and detection stay simulated (fixed rules, not the DOS model)
2. **Prometheus**: Modify `src/dos_sentinel/ingestion/data_ingestor.py` to query Prometheus
3. **Custom Sources**: Add your own data source in `src/dos_sentinel/ingestion/sources/`

See `docs/QUICKSTART_GUIDE.md` for connecting to real data sources.

---

**Questions?** The data flow is: Python generates → HTTP POST → WebSocket → Browser displays! 🎉
