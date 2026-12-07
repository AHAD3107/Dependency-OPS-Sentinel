# Dependency Ops Sentinel (DOS)

[![CI](https://github.com/learningdebunked/Dependency-OPS-Sentinel/actions/workflows/ci.yml/badge.svg)](https://github.com/learningdebunked/Dependency-OPS-Sentinel/actions/workflows/ci.yml)
[![CodeQL](https://github.com/learningdebunked/Dependency-OPS-Sentinel/actions/workflows/codeql.yml/badge.svg)](https://github.com/learningdebunked/Dependency-OPS-Sentinel/actions/workflows/codeql.yml)
[![Python Version](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

**An intelligent dependency monitoring and incident response system that provides real-time anomaly detection, root cause analysis, and automated remediation for complex distributed systems.**

---

## 🚀 Quick Start - Live Dashboard

Get the live monitoring dashboard running in 3 steps:

### Terminal 1: Start API Server
```bash
python -m uvicorn dos_sentinel.api.app:app --reload
```

### Terminal 2: Start Monitoring
```bash
python simulations/monitor_simulation.py --duration 10
```

### Browser: Open Dashboard
Go to **http://localhost:8000**

**That's it!** Your dashboard is now live showing real-time metrics for 11 microservices.

Or start everything with one command: `python scripts/run_dashboard.py 10`

📖 **Full guide:** [docs/DASHBOARD.md](docs/DASHBOARD.md)

---

## 📚 Documentation

- **[Documentation index](docs/README.md)** - All guides in one place
- **[Live Dashboard](docs/DASHBOARD.md)** - Run the real-time dashboard and understand what it shows
- **[Quick Start Guide](docs/QUICKSTART_GUIDE.md)** - Get running with mock data in 10 minutes
- **[System Overview](docs/SYSTEM_OVERVIEW.md)** - Architecture, simulation and ML techniques in depth
- **[Model Training Guide](docs/MODEL_TRAINING_GUIDE.md)** - Train and deploy ML models
- **[API Documentation](http://localhost:8000/docs)** - Interactive API docs (when server is running)

---

## ✨ Features

### 🎯 Core Capabilities

- **Real-time Anomaly Detection**: ML-powered detection using LSTM, Transformer, and Graph Neural Networks
- **Root Cause Analysis**: Advanced causal inference with PC algorithm and Bayesian networks
- **Dependency Graph Analysis**: Specialized GATv2 with multi-head attention for different dependency types
- **Impact Assessment**: Automatic severity classification and business impact evaluation
- **Automated Remediation**: Self-healing actions with rollback capabilities (opt-in, off by default)
- **Live Web Dashboard**: Beautiful real-time monitoring interface with WebSocket updates

### 🔔 Alerting & Notifications

- **Multi-Channel Alerts**: Email, Slack, PagerDuty integration (Email fully implemented)
- **Smart Deduplication**: Prevents alert storms with fingerprint-based deduplication
- **Alert Suppression**: Time-based and condition-based suppression rules
- **Severity-Based Routing**: Critical alerts to multiple channels automatically
- **Alert Acknowledgment**: Track alert status and resolution

### 🧠 Machine Learning Models

- **LSTM Autoencoder**: Time series anomaly detection with reconstruction error
- **Transformer Models**: Attention-based sequence modeling for long-range dependencies
- **Graph Neural Networks**: SpecializedGATv2 with 4 attention heads
- **Temporal Analyzer**: Bidirectional LSTM with multi-head attention
- **Distributed Training**: Multi-GPU support with PyTorch DDP

---

## 📊 Live Dashboard

The live dashboard provides:

- **11 Microservices**: Real-time monitoring of all services
- **Visual Health Indicators**: Color-coded status (🟢 Healthy, 🟡 Degraded, 🔴 Critical)
- **Live Metrics**: CPU, Memory, Latency, Error Rate with animated progress bars
- **Incident Alerts**: Banner notifications for active incidents
- **Streaming Logs**: Real-time system event log
- **Auto-Updates**: WebSocket-based updates every 2 seconds

![Live dashboard](docs/images/dashboard.png)

---

## 💻 Installation

```bash
# 1. Clone and setup
git clone https://github.com/learningdebunked/Dependency-OPS-Sentinel.git
cd Dependency-OPS-Sentinel
python3 -m venv venv && source venv/bin/activate

# 2. Install the package and its dependencies
pip install -e .              # add ".[viz]" for figures, ".[dev]" for tests/linting

# 3. (Optional) Create a local config — built-in defaults are used if it's missing
cp config.example.yaml config.yaml

# 4. Start the dashboard
python -m uvicorn dos_sentinel.api.app:app --reload           # terminal 1
python simulations/monitor_simulation.py --duration 10  # terminal 2
# then open http://localhost:8000
```

---

## 🎮 What You'll See

### Services Monitored (11 total)
- API Gateway - Entry point for all requests
- User Service - Authentication & profiles
- Product Service - Product catalog
- Order Service - Order processing
- Payment Service - Payment processing
- Inventory Service - Stock management
- Notification Service - Email/SMS notifications
- Analytics Service - Usage analytics
- Search Service - Product search
- Database - Data storage
- Cache - Redis cache

### Incident Types (Random, ~10% probability)
- **CPU Spike**: 85-95% usage for 60-180s
- **Memory Leak**: Gradual increase over 120-300s
- **Network Latency**: 500-2000ms delays
- **Error Rate Increase**: 15-30% errors

---

## 📁 Project Structure

```
Dependency-OPS-Sentinel/
├── src/dos_sentinel/
│   ├── api/                    # FastAPI application with WebSocket
│   ├── core/                   # Core analysis engine
│   │   ├── analyzer.py        # Dependency graph analyzer
│   │   ├── graph_models.py    # Graph neural networks
│   │   ├── anomaly_detector.py # Anomaly detection
│   │   └── alerting/          # Alert management
│   ├── ingestion/             # Data collection
│   ├── modeling/              # ML model training
│   └── web/                   # Dashboard pages served by the API
├── simulations/               # Mock data generators (incl. monitor_simulation.py)
├── scripts/                   # Launchers and visualization generators
├── examples/                  # Small runnable examples
├── tests/                     # Unit tests
├── docs/                      # Documentation (start at docs/README.md)
│   └── images/                # Screenshots and generated figures
├── paper/                     # Research paper source and figures
├── prometheus/                # Prometheus config for docker-compose
└── case_study_data/           # Sample data for the e-commerce case study
```

---

## 🔒 Security

The defaults are meant for running locally:

- The server binds to `127.0.0.1` and accepts browser requests only from `localhost:8000`.
- **API keys are off by default.** To require one on write endpoints (`POST /analyze`, `POST /broadcast`, `GET /collect-metrics`):
  ```bash
  export AUTH_ENABLED=true
  export AUTH_API_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(32))")
  ```
  Clients send it as an `X-API-Key` header; the bundled simulations pick up `AUTH_API_KEY` automatically.
- With `APP_ENV=production` the server **refuses to start** unless auth is enabled with a key, `AUTH_SECRET_KEY` is changed, debug is off and CORS is not `*`.
- **Automated remediation is off.** No remediation actions are registered by default. If you register your own and set `FEATURE_AUTO_REMEDIATION=true`, they will run automatically on detected anomalies, so review them carefully first.

---

## 🔧 Troubleshooting

**Dashboard shows "Disconnected"?**
- Check API server is running: `curl http://localhost:8000/health`

**No metrics appearing?**
- Check the simulation terminal is still running and shows no errors

**Port 8000 in use?**
```bash
lsof -ti:8000 | xargs kill -9
```

---

## 📖 Additional Documentation

See the [documentation index](docs/README.md) for the full list.


- [Live Dashboard](docs/DASHBOARD.md) - Complete dashboard documentation
- [Docker Deployment](docs/DOCKER_DEPLOYMENT_GUIDE.md) - Container deployment
- [Visualization Guide](docs/VISUALIZATION_GUIDE.md) - Creating visualizations
- [Model Training](docs/MODEL_TRAINING_GUIDE.md) - Training ML models

---

## 🤝 Contributing

Contributions are welcome! Read the [contributing guide](CONTRIBUTING.md) to get set up, and look for issues labelled [`good first issue`](https://github.com/learningdebunked/Dependency-OPS-Sentinel/labels/good%20first%20issue).

- [Code of Conduct](CODE_OF_CONDUCT.md)
- [Security policy](SECURITY.md): report vulnerabilities privately, not in public issues
- [Changelog](CHANGELOG.md)

---

## 👥 Contributors

- **Susri** ([@susrita345](https://github.com/susrita345)): local setup testing on Windows, issue reporting, open-source community lead

---

## 📄 License

Released under the [MIT License](LICENSE).

If you use DOS in your research, please cite it using [CITATION.cff](CITATION.cff) (GitHub's "Cite this repository" button generates BibTeX and APA from it).

---

## 🙏 Acknowledgments

- FastAPI for the excellent web framework
- PyTorch for ML capabilities
- The open-source community

---

**Made with ❤️ by the DOS Team**

**Enjoy monitoring your distributed system!** 🚀
