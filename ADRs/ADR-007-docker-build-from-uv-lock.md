# Architecture Decision Record: Docker Build Installs Dependencies from uv.lock

**ADR Number:** 007
**Date:** December 2026 (retrospective; the change was merged on 1 December 2026)
**Status:** Proposed (retrospective record of a change already merged in PR #62; awaiting owner acceptance)
**Authors:** TS

## Title
The production image installs the exact, hash-verified package versions in `uv.lock` instead of the newest versions allowed by `pyproject.toml`

## Why this record is retrospective

The change was merged in PR #62 on 1 December 2026 without an ADR. Under the rule added to `CLAUDE.md` alongside this record, a change to how the app is built or deployed needs an ADR in the same PR.

## Context

The Dockerfile ran `pip install .`, and `pyproject.toml` sets only minimum versions (for example `streamlit>=1.49.1`). Each image build therefore installed whatever was newest that day, so production could change with no code change. Two local environments built from the same `pyproject.toml` showed the drift: one had streamlit 1.56 and duckdb 1.5, and one created on 26 November 2026 had streamlit 1.67 and duckdb 2.0.

A `uv.lock` file existed but was not used by the build. It dated from the first commits, pinned streamlit 1.49.1 and duckdb 1.4.1, and was missing `resend` and `sentry-sdk`, both of which the app imports.

The tool's results feed board reports and regulatory discussions. The same code should produce the same results on every build.

## Decision(s)

1. **The Dockerfile installs from `uv.lock`.** It runs `uv export --frozen --no-dev --no-emit-project` and then `uv pip install --system --require-hashes`, so every package version and file hash is fixed by the lock.
2. **The build fails if `uv.lock` is out of step with `pyproject.toml`** (`--frozen`).
3. **uv is pinned** (0.13.11) and removed from the image after the install.
4. **The project is no longer installed as a package.** The app has always run from `/app`.
5. **`uv.lock` was regenerated** to the then-current releases and opted into the build context in `.dockerignore`.
6. **Dependencies are updated deliberately**, with `uv lock --upgrade`, in a PR. The README's "Dependency versions" section gives the steps.

Versions locked on 1 December 2026 (Python 3.11): streamlit 1.67.0, duckdb 2.0.1, pandas 3.1.2, plotly 7.2.0, numpy 2.4.6, scipy 1.17.1.

## Consequences

**Positive**

- Builds are reproducible: the same commit installs the same packages.
- Hash verification guards against a tampered or substituted package.
- A dependency change is visible in a PR diff (`uv.lock`) instead of arriving silently.
- The unit test workflow added alongside this record installs from the same lock, so CI tests what production runs.

**Negative and limits**

- **Dependencies no longer update by themselves, including security fixes.** Someone has to run `uv lock --upgrade` from time to time. Dependabot alerts and security updates are currently off; a scheduled lock update is not yet set up.
- **Deprecations are deferred, not removed.** `st.components.v1.html` is deprecated in Streamlit and must be replaced with `st.iframe` before a lock upgrade to a release that drops it.
- Contributors need `uv` to change dependencies.

## Alternatives considered

Not recorded at the time. Reconstructed for this record:

- **Keep `pip install .` with minimum versions.** Rejected: non-reproducible builds.
- **Exact pins in `pyproject.toml` or a `requirements.txt`.** Fixes top-level versions but not transitive ones or hashes, and duplicates what `uv.lock` already records.
- **Install with `uv sync` into a virtual environment in the image.** Workable, but the image runs a single app as a non-root user with the system interpreter; exporting and installing into the system site-packages kept the existing layout.

## References

- PR #62
- `Dockerfile`, `uv.lock`, `.dockerignore`, `README.md` ("Dependency versions")
- `.github/workflows/tests.yml`
- ADR-004 (migration from Replit to Railway)
