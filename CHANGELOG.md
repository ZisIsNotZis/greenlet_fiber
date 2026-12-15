# Changelog

## 0.1.0 · 2026-12-15

- Register ordinary functions for FIFO scheduling with explicit yields and thread-local queues.
- Wait until all requested handles terminate. A yield alone leaves consumers blocked.
- Surface task failures at the thread root and allow a second drain to continue pending work.
- Package the six cooperative calls and declare the greenlet dependency.

**Breaking changes from the original repository** — Experimental injection, wrapping, preemption and internal modules are removed. Move waits into the waiting callable. Code depending on random order, an external waiter or a root-level time gate needs revision.
