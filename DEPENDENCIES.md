# Dependency Management Guide

This document explains the dependency structure and how to install DOS with different configurations.

---

## 📦 Dependency Files Overview

### Core Files

#### `requirements.txt`
**Purpose:** Core dependencies required to run DOS in production

**Contains:**
- ML/AI frameworks (PyTorch, torch-geometric, etc.)
- Web framework (FastAPI, uvicorn)
- Data processing (numpy, pandas, scikit-learn)
- Cloud integrations (kubernetes, prometheus)
- HTTP client (aiohttp)
- Configuration (pyyaml)
- Optional: Kafka, Redis

**Install:**
```bash
pip install -r requirements.txt
```

#### `requirements-dev.txt`
**Purpose:** Development and testing dependencies

**Contains:**
- Testing frameworks (pytest, pytest-asyncio, pytest-cov)
- Code quality tools (black, flake8, isort, mypy)
- Documentation tools (mkdocs)
- Development utilities (jupyter, ipython)

**Install:**
```bash
pip install -r requirements-dev.txt
```

#### `requirements-modeling.txt`
**Purpose:** Additional ML/AI dependencies for advanced modeling

**Contains:**
- Extended PyTorch ecosystem (torchvision, torchaudio)
- Experiment tracking (tensorboard, mlflow)
- Utilities (tqdm, pyyaml)

**Install:**
```bash
pip install -r requirements-modeling.txt
```

---

## 🚀 Installation Methods

### Method 1: Basic Installation (Recommended for Users)
Install core dependencies only:
```bash
pip install -r requirements.txt
```

### Method 2: Development Installation
Install core + development tools:
```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

### Method 3: Full ML/AI Installation
Install everything including modeling tools:
```bash
pip install -r requirements.txt
pip install -r requirements-modeling.txt
pip install -r requirements-dev.txt
```

### Method 4: Using setup.py (Recommended for Contributors)
Install as an editable package with extras:

**Basic installation:**
```bash
pip install -e .
```

**With development tools:**
```bash
pip install -e ".[dev]"
```

**With modeling tools:**
```bash
pip install -e ".[modeling]"
```

**With documentation tools:**
```bash
pip install -e ".[docs]"
```

**Install everything:**
```bash
pip install -e ".[dev,modeling,docs]"
```

---

## 📋 Dependency Categories

### Core ML/AI Dependencies
| Package | Version | Purpose |
|---------|---------|---------|
| torch | >=2.0.0 | Deep learning framework |
| torch-geometric | >=2.3.0 | Graph neural networks |
| pytorch-lightning | >=2.0.0 | Training framework |
| numpy | >=1.24.0 | Numerical computing |
| pandas | >=2.0.0 | Data manipulation |
| scikit-learn | >=1.2.0 | Machine learning utilities |
| scipy | >=1.10.0 | Scientific computing |

### Web Framework & API
| Package | Version | Purpose |
|---------|---------|---------|
| fastapi | >=0.95.0 | Web framework |
| uvicorn[standard] | >=0.21.0 | ASGI server |
| pydantic | >=1.10.7 | Data validation |
| aiohttp | >=3.8.0 | Async HTTP client |

### Data Processing & Utilities
| Package | Version | Purpose |
|---------|---------|---------|
| python-dotenv | >=1.0.0 | Environment variables |
| pyyaml | >=6.0 | YAML configuration |
| networkx | >=3.0 | Graph algorithms |

### Monitoring & Observability
| Package | Version | Purpose |
|---------|---------|---------|
| prometheus-client | >=0.16.0 | Metrics collection |

### Cloud & Infrastructure
| Package | Version | Purpose |
|---------|---------|---------|
| kubernetes | >=26.1.0 | Kubernetes integration |

### Optional Dependencies
| Package | Version | Purpose |
|---------|---------|---------|
| kafka-python | >=2.0.2 | Message queue (optional) |
| redis | >=4.5.0 | Caching (optional) |

### Modeling Extensions
| Package | Version | Purpose |
|---------|---------|---------|
| torchvision | >=0.15.0 | Computer vision |
| torchaudio | >=2.0.0 | Audio processing |
| tensorboard | >=2.9.0 | Experiment visualization |
| mlflow | >=1.30.0 | Experiment tracking |
| tqdm | >=4.65.0 | Progress bars |

### Development Tools
| Package | Version | Purpose |
|---------|---------|---------|
| pytest | >=7.0.0 | Testing framework |
| pytest-asyncio | >=0.20.0 | Async testing |
| pytest-cov | >=4.0.0 | Coverage reporting |
| black | >=23.0.0 | Code formatting |
| flake8 | >=6.0.0 | Linting |
| isort | >=5.12.0 | Import sorting |
| mypy | >=1.0.0 | Type checking |

---

## 🔧 Troubleshooting

### PyTorch Installation Issues
If you have GPU support, install PyTorch with CUDA:
```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

For CPU-only:
```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
```

### Kubernetes Client Issues
If you're not using Kubernetes features:
```bash
# Install without kubernetes
pip install -r requirements.txt --no-deps
pip install <other packages individually>
```

### Redis/Kafka Optional
These are marked as optional. If you don't need them:
- Skip Redis if not using caching
- Skip Kafka if not using message queues

---

## 📝 Version Compatibility

### Python Versions
- **Minimum:** Python 3.9
- **Recommended:** Python 3.10 or 3.11
- **Tested:** Python 3.9, 3.10, 3.11

### Operating Systems
- ✅ Linux (Ubuntu 20.04+, CentOS 8+)
- ✅ macOS (11.0+)
- ✅ Windows 10/11 (with WSL2 recommended)

---

## 🔄 Updating Dependencies

### Check for outdated packages:
```bash
pip list --outdated
```

### Update all packages:
```bash
pip install --upgrade -r requirements.txt
```

### Update specific package:
```bash
pip install --upgrade <package-name>
```

---

## 📦 Creating a Virtual Environment

### Using venv (recommended):
```bash
python -m venv venv
source venv/bin/activate  # On Windows: .\venv\Scripts\activate
pip install -r requirements.txt
```

### Using conda:
```bash
conda create -n dos python=3.10
conda activate dos
pip install -r requirements.txt
```

---

## 🐳 Docker Installation

If you prefer Docker, all dependencies are included in the Docker image:
```bash
docker-compose up --build
```

---

## 📊 Dependency Graph

```
DOS Core
├── ML/AI Stack
│   ├── torch (PyTorch)
│   ├── torch-geometric (GNNs)
│   ├── pytorch-lightning (Training)
│   └── scikit-learn (ML utilities)
├── Web Stack
│   ├── fastapi (API framework)
│   ├── uvicorn (ASGI server)
│   └── aiohttp (HTTP client)
├── Data Processing
│   ├── numpy (Arrays)
│   ├── pandas (DataFrames)
│   └── networkx (Graphs)
└── Infrastructure
    ├── kubernetes (K8s client)
    ├── prometheus-client (Metrics)
    ├── redis (Caching - optional)
    └── kafka-python (Messaging - optional)
```

---

## 🆘 Support

If you encounter dependency issues:
1. Check this documentation
2. Review the [GitHub Issues](https://github.com/your-org/dependency-ops-sentinel/issues)
3. Contact: poreddykapil@ieee.org

---

**Last Updated:** October 19, 2025  
**Version:** 0.1.0
