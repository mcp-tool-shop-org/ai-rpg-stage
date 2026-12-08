# Contributing to ai-rpg-stage

Thank you for helping improve `ai-rpg-stage`. Every rule and simulation check stays in `ai-rpg-engine`; the stage renders what the engine authorizes and verifies state digests against it.

## Prerequisites

- **Godot 4.7.x** on `PATH` as `godot` (for running the GDScript headless suite and scene import)
- **Python 3.11+** with [`uv`](https://docs.astral.sh/uv/) (for ANDON plate/audio gates, fuzz corpus tests, and linting)
- **Node.js 22+** (for `atlas` boundary checks and building `site/`)
- Optional sibling checkout of [`ai-rpg-engine`](https://github.com/mcp-tool-shop-org/ai-rpg-engine) (`../ai-rpg-engine` or `AI_RPG_ENGINE_DIR`) for live cross-repo play tests

## Local Setup

```bash
# Install locked Python dependencies (numpy, pillow, pytest, ruff)
uv sync --locked --dev

# Install site dependencies cleanly when working on docs/landing page
cd site && npm ci && cd ..
```

## Verification & Testing

### Python tests, linting, and fuzzing (CPU-only, fast)

```bash
# Lint Python tooling and tests
uv run ruff check .

# Run deterministic fuzz corpus & Python gate tests with warnings as errors
uv run pytest -W error

# Continuous Atheris fuzzing (Linux; install optional `fuzz` extra)
uv sync --locked --extra fuzz
uv run python fuzz/fuzz_ai_rpg_stage.py -runs=10000
```

### Godot headless suite & full verification

```bash
# Run project import, all 17 GDScript suites, runtime plate ANDON checks, and site build
./verify.sh

# Skip the Astro site build
./verify.sh --quick
```

### Boundary checks

When adding, moving, or removing files, keep `atlas/boundaries.yaml` up to date and verify the committed boundary map:

```bash
npx --yes @dogfood-lab/atlas@1.28.0 map
npx --yes @dogfood-lab/atlas@1.28.0 check
```

## Pull Request Workflow

1. Branch from `main` with a focused change.
2. Run `uv run ruff check .`, `uv run pytest -W error`, `npx --yes @dogfood-lab/atlas@1.28.0 check`, and `./verify.sh` (when Godot 4.7 is installed).
3. Keep `README.md` launcher options and `tests/` suite manifests synchronized if you add flags or `.gd` test suites.
4. Open a pull request against `main` and ensure all CI checks pass before merging.

## Security

Please report security issues privately following [SECURITY.md](SECURITY.md).
