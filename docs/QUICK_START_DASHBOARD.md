# 🚀 Quick Start - Live Dashboard

## 3-Step Setup (Takes 2 minutes)

### Step 1: Start API Server

Open Terminal 1:

```bash
python -m uvicorn dos.api.app:app --reload
```

Wait for:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Application startup complete.
```

### Step 2: Open Dashboard

```bash
open dashboard.html
```

Or double-click `dashboard.html` in Finder.

### Step 3: Start Monitoring

Open Terminal 2:

```bash
python monitor_simulation.py --duration 10
```

## 🎉 That's It!

Your dashboard is now live at **http://localhost:8000** showing:

- ✅ **11 microservices** with real-time metrics
- 📊 **CPU, Memory, Latency, Error Rate** for each service
- 🚨 **Live incident alerts** (CPU spikes, memory leaks, network issues)
- 📝 **Streaming logs** of all system events
- 🟢🟡🔴 **Color-coded health indicators**

## What You'll See

### Service Cards
Each of the 11 services shows:
- Health indicator (green/yellow/red pulsing dot)
- CPU usage with progress bar
- Memory usage with progress bar
- Latency in milliseconds
- Error rate percentage

### Live Incidents
Random incidents occur every ~1-2 minutes:
- **CPU Spike**: Service CPU jumps to 85-95%
- **Memory Leak**: Memory gradually increases
- **Network Latency**: Response time spikes to 500-2000ms
- **Error Rate Increase**: Errors jump to 15-30%

### System Logs
Bottom panel shows:
- Incident triggers
- Incident resolutions
- System status updates
- All timestamped and color-coded

## Customization

### Longer monitoring:
```bash
python monitor_simulation.py --duration 30  # 30 minutes
```

### Different port:
```bash
# Terminal 1
python -m uvicorn dos.api.app:app --port 8080

# Terminal 2
python monitor_simulation.py --api-url http://localhost:8080
```

## Stopping

Press `Ctrl+C` in both terminals.

## Troubleshooting

### Dashboard shows "Disconnected"
- Check Terminal 1 is still running
- Visit http://localhost:8000/health in browser
- Should show: `{"status":"healthy",...}`

### No metrics appearing
- Check Terminal 2 is running
- Look for "✅ Connected to API server" message
- Check for error messages in terminal

### Port 8000 in use
```bash
lsof -ti:8000 | xargs kill -9
```

Then restart Step 1.

## Files Created

- `dashboard.html` - Beautiful web interface
- `monitor_simulation.py` - Monitoring script
- `src/dos/api/app.py` - API server (already existed, enhanced with WebSocket)

## Next Steps

- Try the full simulation: `python simulations/demo_simulation.py`
- Read the full guide: `DASHBOARD_README.md`
- Train ML models: `MODEL_TRAINING_GUIDE.md`
- Deploy with Docker: `DOCKER_DEPLOYMENT_GUIDE.md`

---

**Enjoy your live monitoring dashboard!** 🎊

Questions? Check `LIVE_DASHBOARD_INSTRUCTIONS.md` for more details.
