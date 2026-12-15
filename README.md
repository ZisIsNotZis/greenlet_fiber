# ![Fiber paths](docs/mark.svg) greenlet_fiber

Run ordinary Python functions in turns on one thread. Each function can pause deep in its call stack and resume when its dependencies finish. A peer can make progress during an explicit yield. Blocking I/O still stalls the thread.

## Try it

Use a fresh virtual environment with Python 3.12 or newer. Install the [GitHub release](https://github.com/ZisIsNotZis/greenlet_fiber/releases/tag/v0.1.0) and run the bundled example from any directory.

```sh
python -m pip install https://github.com/ZisIsNotZis/greenlet_fiber/releases/download/v0.1.0/greenlet_fiber-0.1.0-py3-none-any.whl
python -I -m greenlet_fiber.example
```

The [example](greenlet_fiber/example.py) catches a task failure, resumes the queue and checks all five handles. Look for **all handles terminated**. Keep assertions enabled.

![Terminal output from the installed example](docs/example.svg)

[Terminal recording](docs/example.cast) · [中文看板，可下载后离线打开](dashboard.html) · [Verification](COMPLETION.md)

## Wait for a dependency

Save this as `demo.py` and run `python demo.py` in the same environment.

```python
from greenlet_fiber import fiber, schedule, setlog, wait

setlog(False)  # optional: hide switch diagnostics

def fetch():
    schedule(force=True)  # give another ready fiber a turn
    print('fetch finished')

def consume():
    wait(job)
    assert job.dead  # no resumption while job is merely yielded
    print('safe to consume')

fiber(consume)
job = fiber(fetch)
fiber(print, 'peer ran while fetch yielded')
schedule()  # drain from the calling thread's root greenlet
```

Expected order: `peer ran while fetch yielded`, `fetch finished`, `safe to consume`. `fiber()` registers without running and forwards positional/keyword arguments. Returned greenlets are handles for `.dead` and `wait()`; do not switch, throw into, or reparent them yourself.

## What the cooperative calls guarantee

- At the thread root, `schedule()` drains ready work, including nested registrations. A normal return means no managed work remains ready or blocked; a second empty call does nothing. `schedule(force=True)` is also accepted at the root. Within a running fiber, `schedule()` respects the minimum elapsed slice (`setslice(seconds)`, default 0.1 s); use `force=True` to yield immediately to a ready peer, or `setslice(0)` to omit the gate for ordinary yields. Ready work is FIFO; there is no promise of the old random order or exact switch-log IDs.
- `wait(*handles)` waits for **termination**, not a result or success. It is not gated by the time slice. Repeated or already-dead handles are harmless. Root `wait()` runs the ready queue only until the requested handles are dead; unrelated ready tasks can run on the way, and any leftovers can be drained with `schedule()`. `waitmap(f, row1, row2, ...)` registers `f(*row)` per row and waits for those calls; it returns no results.
- An unhandled task exception reaches the root `schedule()` or root `wait()` promptly, except `greenlet.GreenletExit`, which greenlet treats as termination without raising at the root. When an exception propagates, the failed handle is already dead. The dispatcher makes its waiters eligible but does not continue dispatching before the exception is delivered; catch the exception if work should continue, then call `schedule()` again. A waiter does not receive the dependency's exception. If no ready work can unblock the remaining tasks, the affected `schedule()` or root `wait()` raises `RuntimeError`; there is no cancellation or automatic cycle recovery. A root wait for a different task can still stop successfully if that task terminates.
- Pass only handles from the current thread's scheduler. Foreign, unmanaged and self dependencies raise `ValueError` before blocking. `waiter=` can specify the current greenlet only (or be omitted); another greenlet raises `ValueError` before mutating work. To wait on behalf of a different fiber, put the `wait()` call in that fiber. Unmanaged greenlets cannot drive this dispatcher (`RuntimeError`). These guards are not a sandbox for callers that directly manipulate the returned greenlets.

## Migration and limits

- Import the six names above from `greenlet_fiber`. Queues and handles belong to a single thread. The settings `setlog(bool)` (initially enabled) and `setslice(seconds)` apply across threads. Root dispatch is immediate. Move waits into the waiting function and remove assumptions about random order.
- Internal scheduler arguments such as `finish=`, old submodules and experimental `setpreemptive`, `wrap` and `inject` imports are removed. Code needing preemption cannot migrate unchanged. The [original implementation](https://github.com/ZisIsNotZis/greenlet_fiber/tree/a72519a4b0cde50f63b0339632fce166ffdbbed6) is excluded from the package. Its injection experiment can crash the interpreter. Never mix schedulers.
- For Linux versions see [CI](https://github.com/ZisIsNotZis/greenlet_fiber/actions). Native Windows and large workloads remain unverified. Each task completion scans blocked waiters. Avoid dependency cycles since blocked tasks can remain in the thread for its lifetime.


## Help and changes

[Questions and bug reports](https://github.com/ZisIsNotZis/greenlet_fiber/issues) · [Private security reports](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

[MIT License](LICENSE) · Copyright © 2026 ZisIsNotZis
