# Dependencies

All dependencies are declared in [`pyproject.toml`](../pyproject.toml). There are no `requirements*.txt` files; install the package with the extras you need.

The package is published as `dependency-ops-sentinel` and imported as `dos_sentinel`.

## Installing

```bash
python3 -m venv venv && source venv/bin/activate

pip install -e .                 # core: API server, dashboard, core engine
pip install -e ".[viz]"          # + figures and advanced RCA
pip install -e ".[dev]"          # + tests, linters, pre-commit
pip install -e ".[modeling]"     # + experimental training stack
pip install -e ".[all]"          # everything
```

Extras can be combined, e.g. `pip install -e ".[dev,viz]"`.

## What each group contains

| Group | Packages | Needed for |
|-------|----------|------------|
| core | torch, torch-geometric, numpy, pandas, scikit-learn, scipy, networkx, fastapi, uvicorn, pydantic, python-dotenv, pyyaml, aiohttp, requests | `dos_sentinel` API and core engine, the dashboard simulations, `scripts/run_dashboard.py` |
| `viz` | matplotlib, seaborn, plotly, statsmodels, tqdm | `scripts/generate_visualizations.py`, `paper/generate_figures.py`, `simulations/analyze_case_study.py`, `dos_sentinel.core.rca` |
| `modeling` | torchvision, torchaudio, tensorboard, mlflow, tqdm | `dos_sentinel.modeling` and `examples/modeling/` |
| `dev` | pytest (+ asyncio, cov, mock), httpx, black, isort, flake8, mypy, pre-commit | running tests and linters |
| `docs` | mkdocs, mkdocs-material | building documentation sites |

## Troubleshooting

### PyTorch

`pip install -e .` pulls the default PyTorch wheel for your platform. For a specific build (CPU-only, or a CUDA version), install PyTorch first using the selector at [pytorch.org](https://pytorch.org/get-started/locally/), then install this package:

```bash
pip install torch --index-url https://download.pytorch.org/whl/cpu   # example: CPU-only
pip install -e .
```

### PyTorch Geometric

`torch-geometric` installs from PyPI without extra steps. Its optional compiled extensions (`torch-scatter`, `torch-sparse`) are not required. If you want them, follow the [PyG installation guide](https://pytorch-geometric.readthedocs.io/en/latest/install/installation.html).

## Python versions

Python 3.10 or newer is required (tested on 3.10–3.13).

## Updating dependencies

Edit the `dependencies` or `[project.optional-dependencies]` lists in `pyproject.toml`, then reinstall:

```bash
pip install -e ".[dev]"
```

For Docker, rebuild the image (`docker-compose build app`); the Dockerfile installs from `pyproject.toml`.
