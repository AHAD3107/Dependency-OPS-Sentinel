# 🎯 Live Dashboard - Simple Instructions

## Quick Start (3 Steps)

### Terminal 1: Start API Server

```bash
python -m uvicorn dos.api.app:app --reload
```

Wait until you see:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Application startup complete.
```

### Terminal 2: Start Simulation

```bash
python simulations/web_simulation.py --duration 10
```

### Browser: Open Dashboard

Double-click `dashboard.html` or run:
```bash
open dashboard.html  # macOS
```

## What You'll See

The dashboard updates every 2 seconds with:

### 📊 Service Cards (11 services)
- **API Gateway** - Entry point for all requests
- **User Service** - User authentication & profiles
- **Product Service** - Product catalog
- **Order Service** - Order processing
- **Payment Service** - Payment processing
- **Inventory Service** - Stock management
- **Notification Service** - Email/SMS notifications
- **Analytics Service** - Usage analytics
- **Search Service** - Product search
- **Database** - Data storage
- **Cache** - Redis cache

### 📈 Metrics Per Service
- **CPU Usage** (0-100%)
- **Memory Usage** (0-100%)
- **Latency** (milliseconds)
- **Error Rate** (percentage)

### 🚨 Incidents
Random incidents occur with 10% probability:
- CPU spikes
- Memory leaks
- Network latency
- Error rate increases
- Cascading failures
- Deployment issues
- Config mismatches

### 📝 Live Logs
- System events
- Incident alerts
- Resolution notifications

## Example Output

```
[14:30:15] ✅ All services healthy
[14:31:20] 🚨 INCIDENT: CPU spike in payment-service (Duration: 180s)
[14:34:20] ✅ INCIDENT RESOLVED: payment-service CPU spike
```

## Stopping

Press `Ctrl+C` in both terminals.

## Troubleshooting

**Dashboard shows "Disconnected"?**
- Make sure Terminal 1 (API server) is running
- Check http://localhost:8000/health in your browser

**No metrics appearing?**
- Make sure Terminal 2 (simulation) is running
- Check for errors in the terminal output

**Port 8000 in use?**
```bash
lsof -ti:8000 | xargs kill -9
```

## Advanced Options

### Longer simulation:
```bash
python simulations/web_simulation.py --duration 30  # 30 minutes
```

### More incidents:
```bash
python simulations/web_simulation.py --incident-probability 0.3  # 30% chance
```

### Different port:
```bash
# Terminal 1
python -m uvicorn dos.api.app:app --port 8080

# Terminal 2
python simulations/web_simulation.py --api-url http://localhost:8080
```

Then edit `dashboard.html` line 186 to use port 8080.

## Screenshots

The dashboard features:
- 🟢 Green indicators = Healthy
- 🟡 Yellow indicators = Degraded
- 🔴 Red indicators = Critical
- Animated progress bars
- Real-time updates
- Incident banners

Enjoy monitoring your distributed system! 🚀
