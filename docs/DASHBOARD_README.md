# 🚀 DOS Live Monitoring Dashboard

A beautiful, real-time web dashboard for monitoring your Dependency OPS Sentinel simulation.

![Dashboard Preview](https://img.shields.io/badge/Status-Live-brightgreen) ![Python](https://img.shields.io/badge/Python-3.9+-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-WebSocket-green)

## ✨ Features

- **Real-time Updates**: Metrics refresh every 2 seconds via WebSocket
- **11 Microservices**: Monitor API Gateway, User, Product, Order, Payment, Inventory, Notification, Analytics, Search, Database, and Cache services
- **Visual Health Indicators**: Color-coded status (🟢 Healthy, 🟡 Degraded, 🔴 Critical)
- **Live Incident Tracking**: See incidents as they happen with banner alerts
- **Streaming Logs**: Real-time system event log
- **Responsive Design**: Works on desktop, tablet, and mobile
- **Beautiful UI**: Gradient background, glassmorphism effects, smooth animations

## 🎯 Quick Start

### 1. Start the API Server

```bash
python -m uvicorn dos.api.app:app --reload
```

### 2. Open the Dashboard

```bash
open dashboard.html  # macOS
# or double-click dashboard.html
```

### 3. Start the Simulation

```bash
python simulations/web_simulation.py --duration 10
```

That's it! Watch your dashboard come alive with real-time metrics.

## 📊 Dashboard Components

### Service Cards

Each service displays:
- **Health Indicator**: Pulsing dot showing current status
- **CPU Usage**: Percentage with animated progress bar
- **Memory Usage**: Percentage with animated progress bar
- **Latency**: Response time in milliseconds
- **Error Rate**: Percentage of failed requests

### System Logs

- Timestamped entries
- Color-coded by severity:
  - 🔵 Info (blue border)
  - 🟡 Warning (yellow border)
  - 🔴 Incident (red border)
  - 🟢 Success (green border)
- Auto-scrolling (newest first)
- Keeps last 50 entries

### Incident Alerts

- Banner notification at top of page
- Shows incident type, affected service, and duration
- Auto-dismisses after 10 seconds
- Animated slide-in effect

## 🎮 Simulation Details

### Services Architecture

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

### Incident Types (10% probability per cycle)

1. **CPU Spike**: 85-95% usage for 60-180s
2. **Memory Leak**: Gradual increase over 120-300s
3. **Network Latency**: 500-2000ms delays for 60-180s
4. **Error Rate Increase**: 15-30% errors for 60-120s
5. **Cascading Failure**: Multi-service impact for 120-300s
6. **Deployment Issue**: ImagePullBackOff/CrashLoop for 60-180s
7. **Config Mismatch**: Environment/secrets issues for 60-120s

### Health Status Thresholds

- **Healthy** (🟢): CPU < 60%, Memory < 60%, Errors < 2%
- **Degraded** (🟡): CPU 60-80%, Memory 60-80%, Errors 2-5%
- **Critical** (🔴): CPU > 80%, Memory > 80%, Errors > 5%

## ⚙️ Configuration

### Simulation Duration

```bash
python simulations/web_simulation.py --duration 30  # 30 minutes
```

### Incident Probability

```bash
python simulations/web_simulation.py --incident-probability 0.2  # 20% chance
```

### API URL

```bash
python simulations/web_simulation.py --api-url http://localhost:8080
```

### Custom Port

```bash
# Start API on different port
python -m uvicorn dos.api.app:app --port 8080

# Update dashboard.html line 186:
const port = 8080;  // Change from 8000
```

## 🔧 Troubleshooting

### Dashboard shows "Disconnected"

**Problem**: WebSocket connection failed

**Solutions**:
1. Check API server is running: `curl http://localhost:8000/health`
2. Restart API server
3. Check browser console for errors (F12)

### No metrics appearing

**Problem**: Simulation not sending data

**Solutions**:
1. Check simulation is running: `ps aux | grep web_simulation`
2. Check simulation terminal for errors
3. Verify API server received connection: check API terminal logs

### Port 8000 already in use

**Problem**: Another process using port 8000

**Solution**:
```bash
# Find and kill the process
lsof -ti:8000 | xargs kill -9

# Or use a different port
python -m uvicorn dos.api.app:app --port 8080
```

### WebSocket connection keeps dropping

**Problem**: Network or firewall issues

**Solutions**:
1. Check firewall settings
2. Try using `127.0.0.1` instead of `localhost`
3. Check for proxy/VPN interference

## 📁 Files

- `dashboard.html` - Main dashboard interface
- `src/dos/api/app.py` - FastAPI server with WebSocket support
- `simulations/web_simulation.py` - Enhanced simulation with broadcasting
- `run_dashboard.py` - Automated launcher script
- `start_monitoring.sh` - Bash launcher script

## 🎨 Customization

### Change Colors

Edit `dashboard.html` CSS:

```css
/* Background gradient */
background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);

/* Health indicators */
.health-healthy { background: #10b981; }  /* Green */
.health-degraded { background: #f59e0b; } /* Yellow */
.health-critical { background: #ef4444; } /* Red */
```

### Add More Metrics

Edit `simulations/web_simulation.py`:

```python
all_metrics[service_name] = {
    **metrics,
    'custom_metric': calculate_custom_metric()
}
```

Then update `dashboard.html` to display it.

### Change Update Frequency

Edit `simulations/web_simulation.py`:

```python
await asyncio.sleep(2)  # Change from 2 seconds to desired interval
```

## 🚀 Production Deployment

For production use:

1. **Use HTTPS**: Configure SSL certificates
2. **Authentication**: Add JWT or OAuth
3. **Rate Limiting**: Prevent abuse
4. **Monitoring**: Add Prometheus/Grafana
5. **Scaling**: Use Redis for WebSocket pub/sub

Example with SSL:

```bash
python -m uvicorn dos.api.app:app \
    --host 0.0.0.0 \
    --port 443 \
    --ssl-keyfile /path/to/key.pem \
    --ssl-certfile /path/to/cert.pem
```

## 📚 API Endpoints

- `GET /` - Dashboard HTML
- `GET /health` - Health check
- `POST /analyze` - Analyze component metrics
- `GET /collect-metrics` - Collect from data sources
- `WS /ws/metrics` - WebSocket for real-time updates
- `POST /broadcast` - Broadcast to all WebSocket clients

## 🤝 Contributing

Want to improve the dashboard?

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details

## 🙏 Acknowledgments

- FastAPI for the excellent web framework
- Chart.js for potential future chart integration
- The open-source community

## 📞 Support

- 📖 Documentation: See `LIVE_DASHBOARD_INSTRUCTIONS.md`
- 🐛 Issues: Report on GitHub
- 💬 Discussions: GitHub Discussions

---

**Enjoy monitoring your distributed system!** 🎉

Made with ❤️ by the DOS Team
