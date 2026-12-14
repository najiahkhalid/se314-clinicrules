# Git workflow for the Phase 3 deliverable

The marker wants **evidence of teamwork**: feature branches, atomic commits, merged PRs with *documented peer reviews*.
That evidence has to be real. A file cannot create it, so this page is a procedure. **Do not fake reviews or
back-date commits**; examiners check GitHub's timeline and the review comments.

## 0. Important: your zip has no `.git` folder
Do **not** upload the zip as a new repo (you would lose history). Use your existing clone:

```bash
cd se314-clinicrules                 # your real clone
git checkout feature/clinic-dsl && git pull
git checkout -b main-phase3-base     # optional safety branch
```
Then copy the new files into it (they only *add* files; nothing existing is edited).

## 1. Rules for the team
* `main` (or your default branch) is **protected**: GitHub -> Settings -> Branches -> require a pull request and
  >= 1 approval before merging.
* Branch names: `feature/<topic>` for new work, `bugfix/<topic>` for fixes, `docs/<topic>` for documentation.
* One author per branch; **a different teammate reviews** (never self-merge).
* Commit message: `<type>: <imperative summary>` (<= 72 chars), body says *why*. Types: `feat`, `fix`, `test`, `docs`, `refactor`.
* **Atomic commit** = one logical change that builds and passes tests on its own. Use `git add -p` or add named files.

## 2. Suggested split (5 branches / PRs, one per team member where possible)

| # | Branch | Files in it | Atomic commits (in order) |
|---|---|---|---|
| 1 | `feature/live-telemetry-stream` | `live/__init__.py`, `live/telemetry.py` | `feat: add immutable TelemetryReading with OSCE-case conversion` / `feat: add seeded TelemetrySimulator and queue producer` |
| 2 | `feature/thread-safe-repositories` | `live/repository.py`, `tests/test_live_threadsafety.py` | `feat: add AtomicCounter and Metrics guarded by Lock` / `feat: add AlertRepository and SessionRegistry` / `test: prove lost updates without lock and none with it` |
| 3 | `feature/hot-reload-ruleset` | `live/ruleset.py`, `tests/test_live_ruleset.py` | `feat: add RuleSetHolder with atomic engine swap` / `test: bad reload keeps old rules` |
| 4 | `feature/zone-agent-worker` | `live/executor.py`, `live/worker.py`, `live/monitor.py`, `rules/telemetry.crl`, `tests/test_live_monitor.py` | `feat: add ActionExecutor dispatch table` / `feat: add ZoneAgentWorker thread` / `feat: add ClinicMonitor coordinator` / `feat: add telemetry.crl live policy` / `test: concurrent run equals sequential reference` |
| 5 | `docs/phase3-guide-and-diagrams` | `live/run_live.py`, `live/race_demo.py`, `PHASE3_GUIDE.md`, `docs/*`, `.github/*`, `report/figures/*` | `feat: add live demo CLI and race demo` / `docs: add parse-tree/AST, pipeline, architecture and race diagrams` / `docs: add Phase 3 guide and git workflow` |

Order of merging: 1 -> 2 -> 3 -> 4 -> 5 (4 needs 1-3; the tests of 4 import them). Merge each PR with
**"Create a merge commit"** or **"Squash"** (agree one style) *after* approval, then `git pull` on `main` before the next branch.

### Commands for one branch (example: branch 2)
```bash
git checkout main && git pull
git checkout -b feature/thread-safe-repositories
# copy only this branch's files in, then:
git add clinic_dsl/live/repository.py
git commit -m "feat: add AtomicCounter and Metrics guarded by Lock" \
           -m "x += 1 is read-modify-write; the Lock makes it indivisible."
git add clinic_dsl/tests/test_live_threadsafety.py
git commit -m "test: prove lost updates without lock and none with it"
python -m pytest                       # must pass BEFORE pushing
git push -u origin feature/thread-safe-repositories
```
Then on GitHub: **New pull request**, base `main`, the template in `.github/pull_request_template.md` opens automatically.

> Branches 2-4 import from branch 1 (and `live/__init__.py`). When working in parallel, create each branch
> from `main` *after* the previous PR is merged, or branch from the previous feature branch and say so in the PR.

## 3. A real `bugfix/*` branch
Create one **when a reviewer finds something real**; do not invent a bug. Good review topics in this code:
* `SessionRegistry.get` + `update` is two lock acquisitions (documented limitation, see `PHASE3_GUIDE.md` section 5).
  A reviewer can ask for `evaluate`-inside-`update` or a per-patient lock -> `bugfix/session-registry-atomicity`.
* `UnsafeCounter` lives in `repository.py` (test-only code in production module) -> `refactor`.
* Logging of every `stop_consultation` at WARNING may be noisy -> configurable level.
Workflow: reviewer comments on the PR -> author pushes a *follow-up commit* on the same branch (`fix: address review ...`)
-> reviewer re-approves -> merge. Visible review rounds are exactly what the marker wants.

## 4. How to review (reviewer's procedure)
1. Read the diff on GitHub; check out the branch locally and run `python -m pytest`.
2. Use the checklist in `.github/pull_request_template.md`; leave **inline comments** on specific lines
   (at least 2 substantive ones: a question or a suggestion, not only "LGTM").
3. Submit the review with **Approve** or **Request changes**.
4. Copy the key points into `docs/CODE_REVIEW_LOG.md` (the evidence page for your report: PR link, reviewer, findings, resolution).

## 5. What to screenshot / link in the report
* The branch list, the merged-PR list (with numbers), one PR conversation with review comments, `git log --oneline --graph --all`.
