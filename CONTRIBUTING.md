# Contributing to Dependency Ops Sentinel

Thanks for your interest in improving DOS! Bug reports, documentation fixes, new features and research ideas are all welcome.

By participating you agree to follow our [Code of Conduct](CODE_OF_CONDUCT.md).

## Ways to contribute

- **Report a bug**: open an issue using the *Bug report* template. Include steps to reproduce, what you expected and what happened.
- **Suggest a feature**: open an issue using the *Feature request* template so we can discuss it before you write code.
- **Improve the docs**: typo fixes and clarifications can go straight to a pull request.
- **Pick up an issue**: look for issues labelled [`good first issue`](https://github.com/learningdebunked/Dependency-OPS-Sentinel/labels/good%20first%20issue) or [`help wanted`](https://github.com/learningdebunked/Dependency-OPS-Sentinel/labels/help%20wanted). Comment on the issue first so work isn't duplicated.

Found a security problem? Please **don't** open a public issue. See [SECURITY.md](SECURITY.md).

## Development setup

You need Python 3.10 or newer and Git.

```bash
# Fork the repo on GitHub, then:
git clone https://github.com/<your-username>/Dependency-OPS-Sentinel.git
cd Dependency-OPS-Sentinel
python3 -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -e ".[dev]"            # add ",viz" if you work on figures or core/rca
pre-commit install                 # format and check files on every commit
```

PyTorch is a large download. If you only need CPU builds, install it first with `pip install torch --index-url https://download.pytorch.org/whl/cpu`. See [docs/DEPENDENCIES.md](docs/DEPENDENCIES.md) for the optional extras.

Check that everything works:

```bash
python -m uvicorn dos_sentinel.api.app:app --reload     # then open http://localhost:8000
python simulations/monitor_simulation.py --duration 1   # in a second terminal
```

## Project layout

| Path | What lives there |
|------|------------------|
| `src/dos_sentinel/api/` | FastAPI server, WebSocket stream, API-key auth |
| `src/dos_sentinel/core/` | Analysis engine: graph + temporal models, RCA, remediation, alerting |
| `src/dos_sentinel/ingestion/` | Data source connectors (currently return mock data) |
| `src/dos_sentinel/modeling/` | Experimental training stack |
| `src/dos_sentinel/web/` | Dashboard pages served by the API |
| `simulations/` | Mock data generators that drive the dashboard |
| `tests/` | pytest suite |
| `docs/` | Documentation ([index](docs/README.md)) |
| `paper/` | Research paper source and figures |

[docs/SYSTEM_OVERVIEW.md](docs/SYSTEM_OVERVIEW.md) explains the architecture in depth.

## Making a change

1. Create a branch from `main`: `git checkout -b fix/short-description`.
2. Make your change. Keep pull requests focused on one thing; small PRs get reviewed faster.
3. Add or update tests for behaviour you change, and update docs if users will notice the difference.
4. Run the checks below.
5. Add a line under **Unreleased** in [CHANGELOG.md](CHANGELOG.md) for user-visible changes.
6. Push and open a pull request. Fill in the template and link the issue it addresses (`Fixes #123`).

### Checks

```bash
pytest                       # tests, with coverage
pre-commit run --all-files   # black, isort, flake8 and file hygiene checks
```

CI runs the same checks on every pull request: pre-commit, the test suite on Python 3.10–3.13 (plus macOS and Windows on 3.12), and a package build that installs the wheel and starts the API. All of them must pass before merging.

flake8 currently enforces only bug-level checks (syntax errors, undefined names); the stricter style rules will be turned on as existing warnings are cleaned up. `mypy src` is useful but not yet required.

Benchmarks are skipped by default; run them with `pytest tests/benchmark --benchmark-only`.

## Coding guidelines

- Follow the existing style: `black` with line length 100, `isort` with the black profile.
- Use type hints and docstrings for public functions and classes.
- Use `logging`, not `print`, inside `src/`.
- **Security-sensitive code:**
  - Any new endpoint that changes state or triggers data collection must use `dependencies=[Depends(require_api_key)]`.
  - Never add remediation actions that run by default. Remediation must stay opt-in (`auto_remediate=True` plus explicit actions).
  - Don't log secrets or return internal exception messages in API responses.
- Don't commit `config.yaml`, `.env`, model weights or generated outputs; `.gitignore` covers the common cases.

## Commit messages

Write a short summary line in the imperative mood ("Add Slack notifier", not "Added…"), then a blank line and, if useful, a few lines explaining *why*.

## Research contributions

DOS accompanies a research paper (`paper/`). If your change affects reported results, such as models, thresholds or evaluation scripts, say so in the PR so we can check reproducibility. If you use DOS in your own research, please cite it (see [CITATION.cff](CITATION.cff)).

## Questions

Open an issue using the *Question* template. Thanks for contributing!
