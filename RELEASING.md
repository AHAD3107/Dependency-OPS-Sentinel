# Releasing

Releases are published automatically when a version tag is pushed. The [release workflow](.github/workflows/release.yml):

1. checks that the tag matches `__version__` and that `CHANGELOG.md` has an entry for it,
2. builds the sdist and wheel and publishes them to [PyPI](https://pypi.org/project/dependency-ops-sentinel/) using trusted publishing (no API token is stored in GitHub),
3. creates a GitHub release with the changelog section as release notes, and
4. pushes a Docker image to `ghcr.io/learningdebunked/dependency-ops-sentinel` tagged `X.Y.Z`, `X.Y` and `latest`.

## One-time setup (maintainers)

**PyPI trusted publisher.** Sign in at pypi.org, open *Your account → Publishing → Add a new pending publisher*, and enter:

| Field | Value |
|-------|-------|
| PyPI project name | `dependency-ops-sentinel` |
| Owner | `learningdebunked` |
| Repository name | `Dependency-OPS-Sentinel` |
| Workflow name | `release.yml` |
| Environment name | `pypi` |

The first successful release creates the project on PyPI.

**GitHub environment (recommended).** Under *Settings → Environments → pypi*, add yourself as a required reviewer so every PyPI upload waits for your approval. The environment is created automatically on the first release run if it doesn't exist.

**Container package visibility.** After the first release, set the `dependency-ops-sentinel` package to public under *Your profile → Packages → Package settings*, and link it to this repository if GitHub hasn't already.

## Cutting a release

1. Make sure `main` is green in CI.
2. In a pull request:
   - bump `__version__` in `src/dos_sentinel/__init__.py` (versions follow [SemVer](https://semver.org/); while in `0.x`, breaking changes bump the minor version),
   - move the **Unreleased** entries in `CHANGELOG.md` under a new `## [X.Y.Z] - YYYY-MM-DD` heading and update the links at the bottom,
   - update `version` and `date-released` in `CITATION.cff`.
3. Merge the pull request, then tag the merge commit and push the tag:
   ```bash
   git checkout main && git pull
   git tag -a vX.Y.Z -m "vX.Y.Z"
   git push origin vX.Y.Z
   ```
4. Watch the *Release* workflow in the Actions tab and approve the `pypi` deployment if you set up a reviewer.
5. Check the [PyPI page](https://pypi.org/project/dependency-ops-sentinel/) and the GitHub release, and try `pip install dependency-ops-sentinel==X.Y.Z` in a fresh environment.

If a release fails after PyPI accepted the upload, don't reuse the version number: PyPI never allows re-uploading a version. Fix the problem and release `X.Y.Z+1`.
