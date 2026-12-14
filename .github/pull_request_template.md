## What does this PR do?
<!-- One paragraph. Link the branch purpose, e.g. "adds thread-safe repositories for Phase 3". -->

## Why?
<!-- Which requirement or problem does it address? -->

## How was it tested?
- [ ] `python -m pytest` passes locally (paste the summary line)
- [ ] Concurrency changes: ran the new tests several times (flaky tests are bugs)
- [ ] Demo run: `python -m clinic_dsl.live.run_live`

## Author checklist
- [ ] Commits are atomic with clear messages (`feat:`, `fix:`, `test:`, `docs:`)
- [ ] No unrelated changes; no generated files or secrets committed
- [ ] Public classes/functions have docstrings

## Reviewer checklist (reviewer ticks and comments inline)
- [ ] Every shared mutable object is accessed only inside `with lock:`
- [ ] No lock is held while calling code that takes another lock (deadlock)
- [ ] Locks are held for the shortest possible time (no rule evaluation or I/O inside)
- [ ] Shared data is returned as a copy, not as the live list/dict
- [ ] Threads can always terminate (sentinel / stop event, no unbounded blocking)
- [ ] A bad input cannot kill a worker thread
- [ ] Tests would fail if the bug they protect against came back
- [ ] Names, docstrings and comments are clear

## Review summary (filled in by reviewer)
**Reviewer:** @
**Verdict:** Approve / Request changes
**Main findings:**
