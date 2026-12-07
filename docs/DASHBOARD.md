# Live Monitoring Dashboard

A real-time web dashboard that shows the health of a simulated microservice system. Metrics are streamed from a simulation to the API server, which pushes them to the browser over a WebSocket every 2 seconds.

![Live dashboard](images/dashboard.png)

> The dashboard runs on **simulated data**. It does not use the ML models; health status is worked out in the browser from simple metric thresholds (see [Health status thresholds](#health-status-thresholds)).

## Quick start

Install the project first (see the [README](../README.md#-installation)), then pick one of these.

### Option 1: One command

```bash
python scripts/run_dashboard.py 10     # run for 10 minutes
# or
./scripts/start_dashboard.sh
```

Both start the API server on port 8000, open the dashboard and run the simulation. Press `Ctrl+C` to stop.

### Option 2: Step by step

```bash
# Terminal 1: API server (also serves the dashboard)
python -m uvicorn dos_sentinel.api.app:app --reload

# Terminal 2: simulation that feeds the dashboard
python simulations/web_simulation.py --duration 10
```

Then open **http://localhost:8000** in your browser. You can also open `src/dos_sentinel/web/dashboard.html` directly as a file; it connects to `localhost:8000` by default.

`simulations/monitor_simulation.py` is a lighter, standalone alternative to `web_simulation.py` with the same `--duration` and `--api-url` options.

### Pages

| URL | What it shows |
|-----|---------------|
| `http://localhost:8000/` | Service health cards, incident banners, live logs (`src/dos_sentinel/web/dashboard.html`) |
| `http://localhost:8000/performance` | Per-signal performance charts (`src/dos_sentinel/web/performance_dashboard.html`) |
| `http://localhost:8000/docs` | Interactive API documentation |

## What you'll see

### Service cards

One card for each of the 11 simulated services (API Gateway, User, Product, Order, Payment, Inventory, Notification, Analytics, Search, Database, Cache). Each shows:

- **Health indicator**: pulsing dot (🟢 healthy, 🟡 degraded, 🔴 critical)
- **CPU** and **memory** usage with progress bars
- **Latency** in milliseconds
- **Error rate** as a percentage

### Incident alerts

A banner at the top of the page shows the incident type, affected service and duration, and dismisses itself after 10 seconds.

### System logs

Timestamped events, newest first, colour-coded by severity (info, warning, incident, success). The last 50 entries are kept.

![Dashboard detail view](images/dashboard-detail-view.png)

## How the simulation works

### Service dependencies

```
Client → API Gateway → {
    User Service → Database, Cache
    Product Service → Database, Cache, Inventory
    Order Service → User, Product, Payment, Inventory, Notification
    Payment Service → Payment Processor, Notification
    Search Service
    Analytics Service
}
```

### Incident types (10% chance per cycle by default)

1. **CPU spike**: 85–95% usage for 60–180 s
2. **Memory leak**: gradual increase over 120–300 s
3. **Network latency**: 500–2000 ms delays for 60–180 s
4. **Error rate increase**: 15–30% errors for 60–120 s
5. **Cascading failure**: multi-service impact for 120–300 s
6. **Deployment issue**: ImagePullBackOff / CrashLoop for 60–180 s
7. **Config mismatch**: environment / secrets issues for 60–120 s

### Health status thresholds

| Status | CPU | Memory | Error rate |
|--------|-----|--------|------------|
| 🟢 Healthy | < 60% | < 60% | < 2% |
| 🟡 Degraded | 60–80% | 60–80% | 2–5% |
| 🔴 Critical | > 80% | > 80% | > 5% |

## Options

```bash
# Longer run (minutes)
python simulations/web_simulation.py --duration 30

# More incidents
python simulations/web_simulation.py --incident-probability 0.2

# API on a different port
python -m uvicorn dos_sentinel.api.app:app --port 8080
python simulations/web_simulation.py --api-url http://localhost:8080
```

When the dashboard is served by the API (`http://localhost:8080/`), it connects to whatever host and port it was loaded from, so no other change is needed.

## Troubleshooting

**Dashboard shows "Disconnected"**

1. Check the API server is running: `curl http://localhost:8000/health`
2. Restart the API server.
3. Look for errors in the browser console (F12).

**No metrics appear**

1. Check the simulation is running and its terminal shows no errors.
2. Check that the simulation's `--api-url` matches the API server's address.

**Port 8000 is already in use**

```bash
lsof -ti:8000 | xargs kill -9      # stop whatever is using it
# or run on another port, as shown above
```

**WebSocket keeps dropping**

Try `127.0.0.1` instead of `localhost`, and check for firewall, proxy or VPN interference.

## Customising

- **Colours and layout**: edit the CSS in `src/dos_sentinel/web/dashboard.html`.
- **Extra metrics**: add fields to `all_metrics[service_name]` in `simulations/web_simulation.py`, then display them in `src/dos_sentinel/web/dashboard.html`.
- **Update interval**: change `await asyncio.sleep(2)` in `simulations/web_simulation.py`.

## Running beyond a demo

Authentication is off by default so the demo works out of the box; the launchers bind to `127.0.0.1` so nothing is reachable from other machines. Before exposing the API:

- Turn on API keys: `AUTH_ENABLED=true AUTH_API_KEY=<key>`. The simulations read the same `AUTH_API_KEY` variable and send it automatically.
- Set `APP_ENV=production`, which refuses to start with unsafe settings.
- Serve it over HTTPS behind a reverse proxy.

The WebSocket stream (`/ws/metrics`) and the dashboard pages are read-only and stay public even with auth on. Rate limiting is not implemented yet.

See [Security](../README.md#-security) in the README.

## Related API endpoints

- `GET /` – dashboard page
- `GET /performance` – performance charts page
- `GET /health` – health check
- `WS /ws/metrics` – real-time metrics stream
- `POST /broadcast` – send metrics to all connected dashboards
