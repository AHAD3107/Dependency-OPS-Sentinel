## What does this change?

<!-- A short description of the change and why it's needed. -->

Fixes #

## Type of change

- [ ] Bug fix
- [ ] New feature
- [ ] Documentation
- [ ] Refactor / cleanup
- [ ] Breaking change (users must update code, config or commands)

## How was it tested?

<!-- Commands you ran, new tests added, screenshots for dashboard changes. -->

## Checklist

- [ ] `pytest` passes for the areas I touched, and I didn't add new failures
- [ ] Files I changed are formatted with `black` and `isort`, and `flake8` is clean for them
- [ ] I added or updated tests where it makes sense
- [ ] I updated the docs for user-visible changes
- [ ] I added an entry under **Unreleased** in `CHANGELOG.md` for user-visible changes
- [ ] New state-changing endpoints use `Depends(require_api_key)`; no remediation runs by default; no secrets in logs or responses
- [ ] If this affects results reported in the paper, I explained how below
