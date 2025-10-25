# 🚀 DOS Live Monitoring Dashboard - Quick Start

## Option 1: Automated Start (Recommended)

Run this single command:

```bash
python run_dashboard.py 5
```

This will:
- Start the API server on http://localhost:8000
- Run the simulation for 5 minutes
- Automatically open the dashboard

## Option 2: Manual Start (More Control)

### Step 1: Start the API Server

Open a terminal and run:

```bash
python -m uvicorn dos.api.app:app --reload --host 0.0.0.0 --port 8000
```

You should see:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete.
```

### Step 2: Open the Dashboard

Open `dashboard.html` in your web browser:

```bash
open dashboard.html  # macOS
# or
xdg-open dashboard.html  # Linux
# or just double-click the file
```

### Step 3: Start the Simulation

Open another terminal and run:

```bash
python simulations/web_simulation.py --duration 10
```

## What You'll See

The dashboard will show:

- **Real-time Service Metrics**: CPU, Memory, Latency, Error Rate for all 11 services
- **Health Indicators**: Color-coded status (Green=Healthy, Yellow=Degraded, Red=Critical)
- **Live Logs**: Streaming system events and incidents
- **Incident Alerts**: Banner notifications when incidents occur
- **Progress Bars**: Visual representation of resource usage

## Services Monitored

1. API Gateway
2. User Service
3. Product Service
4. Order Service
5. Payment Service
6. Inventory Service
7. Notification Service
8. Analytics Service
9. Search Service
10. Database
11. Cache

## Incident Types You'll See

- CPU Spikes (85-95% usage)
- Memory Leaks (gradual increase)
- Network Latency (500-2000ms)
- Error Rate Increases (15-30%)
- Cascading Failures (multi-service)
- Deployment Issues
- Config Mismatches

## Troubleshooting

### Dashboard shows "Disconnected"

Make sure the API server is running on port 8000:

```bash
curl http://localhost:8000/health
```

Should return: `{"status":"healthy","version":"0.1.0","timestamp":"..."}`

### No metrics appearing

Make sure the simulation is running:

```bash
ps aux | grep web_simulation
```

### Port 8000 already in use

Kill the existing process:

```bash
lsof -ti:8000 | xargs kill -9
```

Then restart the API server.

## Customization

### Change simulation duration:

```bash
python simulations/web_simulation.py --duration 20  # 20 minutes
```

### Change incident probability:

```bash
python simulations/web_simulation.py --incident-probability 0.2  # 20% chance per cycle
```

### Use different API port:

```bash
# Start API on port 8080
python -m uvicorn dos.api.app:app --port 8080

# Connect simulation to it
python simulations/web_simulation.py --api-url http://localhost:8080
```

## Stopping Everything

Press `Ctrl+C` in each terminal window, or run:

```bash
# Kill API server
lsof -ti:8000 | xargs kill -9

# Kill simulation
pkill -f web_simulation
```

## Next Steps

- Check out the [QUICKSTART_GUIDE.md](QUICKSTART_GUIDE.md) for more features
- Read [MODEL_TRAINING_GUIDE.md](MODEL_TRAINING_GUIDE.md) to train ML models
- Explore the API at http://localhost:8000/docs
