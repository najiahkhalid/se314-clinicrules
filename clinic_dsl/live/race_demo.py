"""Shows WHY locks are needed: the same workload on an unsafe and a safe counter.

    python -m clinic_dsl.live.race_demo
"""
from __future__ import annotations

import threading

from .repository import AtomicCounter, UnsafeCounter


def hammer(counter, threads: int = 8, per_thread: int = 5000) -> int:
    def work() -> None:
        for _ in range(per_thread):
            counter.increment()
    ts = [threading.Thread(target=work) for _ in range(threads)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    return counter.value


def main() -> None:
    expected = 8 * 5000
    unsafe = hammer(UnsafeCounter())
    safe = hammer(AtomicCounter())
    print(f"expected            : {expected}")
    print(f"UnsafeCounter (no lock): {unsafe}  -> lost {expected - unsafe} updates (RACE CONDITION)")
    print(f"AtomicCounter (Lock)   : {safe}  -> lost {expected - safe} updates")


if __name__ == "__main__":
    main()
