# ai-rpg-stage: how it works

Mapped at 2026-12-08 from commit 909f0e2 by Atlas 1.28.0.

## What this is

13 parts, mostly GDScript (43 files), Python (11), JavaScript (3), CSS (2), TypeScript (2), shell (2) and Astro (1). Work enters through 5 doors; the busiest is ci, which reaches 7 parts. It deploys a site to GitHub Pages. People run the game.

## What changed since 2026-12-05 (330dee6)

- tests now imports fuzz.
- ci's pull request trigger now also names `fuzz/**`, `pyproject.toml` and `uv.lock`.
- ci's push trigger now also names `fuzz/**`, `pyproject.toml` and `uv.lock`.
- ci now also runs tests/.
- And 2 more changes to doors.
- README.md is now also read by pyproject.toml.
- assets/dimetric/MANIFEST.json is now read by tests/test_fuzz_corpus.py.
- assets/dimetric/andon/ is now also read by fuzz/fuzz_ai_rpg_stage.py.
- And 3 more new writers and readers of places.
- fuzz is a new part, drawn from `fuzz/**`.
- 8 files added and 12 changed content, across 5 parts.

## What comes in

1. **ci.** On a pull request touching 15 paths; on a push touching 15 paths; or by hand. On a push, or a pull request from a fork, it runs tools/check_ci_log.sh, tools/headless.gd, which runs the 17 test suites under tests/ it finds at run time and tests/; checks assets/, fuzz/, tools/iso_andon.py and 1 more.
2. **Deploy site to GitHub Pages.** On a push to main touching 2 paths; or by hand. Runs site/astro.config.mjs and site/src/.
3. **OpenSSF Scorecard.** On a `branch_protection_rule` event; on a schedule (`29 11 * * 3`), Wednesday at 11:29 UTC; or by hand. Runs no file this map can see.
4. **Bump upstream pins.** On a schedule (`0 7 * * 1`), Monday at 07:00 UTC; or by hand. Runs no file this map can see.
5. **the game** (what Godot runs). Starts stage/diorama.tscn.

## What happens through ci

1. On a push, or a pull request from a fork, it runs tools/check_ci_log.sh, tools/headless.gd, which runs the 17 test suites under tests/ it finds at run time and tests/; checks assets/, fuzz/, tools/iso_andon.py and 1 more.
2. That reaches client (6 files) and stage (15 files).
3. That reaches fixtures (1 file).
4. It writes to fixtures/.

## Who reads the results

- **fixtures/** is read by stage/diorama.gd, stage/iso/iso_world.gd and tools/play.mjs, and by 3 tests.

## The other doors

**Deploy site to GitHub Pages** runs site/astro.config.mjs and site/src/, and deploys the site.

**OpenSSF Scorecard** runs no file this map can see and uploads a SARIF report to code scanning.

**Bump upstream pins** runs no file this map can see, writes to .github/upstream-pins.env, commits .github/upstream-pins.env and pushes to a branch for review, never to main, opens an issue, and reads other repositories through the GitHub API.

**the game** (what Godot runs) starts stage/diorama.tscn and reaches client and fixtures.

## What breaks what

- **client** is imported by 1 part (stage), and by 1 more only from tests; it sits on the path of 2 doors.
- **stage** is imported by 1 part (tools), and by 1 more only from tests; it sits on the path of 2 doors.
- **fixtures** is imported by 1 part (stage) and sits on the path of 2 doors.
- **fuzz** is imported only from tests, by 1 part (tests), and sits on the path of 1 door.
- **tools** is imported only from tests, by 1 part (tests), and sits on the path of 1 door.
- **fixtures/** is written by .github and read by stage and tools, and by 3 tests; a hand edit reaches every reader.

## What tends to change together

No two source files changed together often enough to name.

Window: 180 days; a pair counts from 3 shared commits, since 0 source files reach 10 revisions; the floor rises to 10 when 25 do.

## What no test touches

- **assets** is imported by no test.

verify.sh runs in no workflow.

## Written but never read

- **assets/felt/MANIFEST.json** is written by assets/felt/synth_felt_pack.py and read by nothing else in this repository.

## Helpers that look duplicated

No two parts export a helper that looks alike.

## Generated, never hand-edited

- **assets/dimetric/MANIFEST.json** is written by assets/dimetric/andon/build_manifest.py.
- **assets/felt/MANIFEST.json** is written by assets/felt/synth_felt_pack.py.
- **fixtures/** is written by .github/workflows/ci.yml.

## Hand-authored

People write the repository root and site/. The data in audio/ and docs/ is written by no code this map names; 3 writes with paths built at run time may land here.

- **.github/upstream-pins.env** is written by .github/workflows/bump-upstream-pins.yml, and by people: 8 of its 8 commits in the window are theirs.

## Where to start

.github/workflows/ci.yml → tools/headless.gd → tools/test_case.gd

Read those in order to follow one push, or pull request from a fork, end to end.

## What this map cannot see

- 11 imports could not be resolved: `fuzz/fuzz_ai_rpg_stage.py` imports `andon_wav`, which is no module on its import path and no declared dependency; `fuzz/fuzz_ai_rpg_stage.py` imports `build_manifest`, which is no module on its import path and no declared dependency; `fuzz/fuzz_ai_rpg_stage.py` imports `diamond_clip`, which is no module on its import path and no declared dependency; and 8 more.
- 3 writes and 12 reads use paths built at run time and are not named here.
- 4 writes go to places this repository does not track, so they are not listed as generated.
- 5 writes and 4 reads go to a path their caller passes, not to this repository.
- 2 writes go to a temporary directory, not to this repository.
- 2 commands are built at run time and not followed.
- Statistics confidence is low: fewer than 25 source files reach 10 revisions in the window.

Regenerate with `npx --yes @dogfood-lab/atlas map`.
