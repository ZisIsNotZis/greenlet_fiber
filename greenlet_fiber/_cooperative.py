"""Thread-local, explicitly cooperative scheduling for the package entry point."""

from collections import deque
from functools import partial
from threading import current_thread, local
from time import monotonic
from weakref import WeakSet

from greenlet import getcurrent, greenlet


_state = local()
_slice = 0.1
_log = True


class _Dispatcher:
    def __init__(self, owner):
        self.owner = owner
        self.running = None
        self.ready = deque()
        self.blocked = {}
        self.handles = WeakSet()
        self.last_dispatch = 0.0

    def spawn(self, f, args, kwargs):
        task = greenlet(partial(f, *args, **kwargs), parent=self.owner)
        self.handles.add(task)
        self.ready.append(task)
        return task

    def retire(self, task):
        # The owner's switch has returned, and task.dead has been checked.
        for waiter, pending in list(self.blocked.items()):
            pending.discard(task)
            if not pending:
                del self.blocked[waiter]
                self.ready.append(waiter)

    def pump(self, until=None):
        while until is None or until:
            if not self.ready:
                if self.blocked:
                    raise RuntimeError('cannot make progress: fibers remain blocked (possible cyclic wait)')
                if until is not None:
                    raise RuntimeError('cannot make progress: dependency has no runnable task')
                return
            task = self.ready[0]
            if _log:
                print(end=f'[schedule {current_thread().name}] {id(self.owner):x} -> {id(task):x}\n')
            self.ready.popleft()
            self.last_dispatch = monotonic()
            self.running = task
            try:
                task.switch()
            finally:
                self.running = None
                if task.dead:
                    self.retire(task)
                    if until is not None:
                        until.discard(task)


def _dispatcher():
    current = getcurrent()
    dispatcher = getattr(_state, 'dispatcher', None)
    if dispatcher is None and current.parent is None:
        dispatcher = _state.dispatcher = _Dispatcher(current)
    if dispatcher is None or (current is not dispatcher.owner and current is not dispatcher.running):
        raise RuntimeError('cooperative calls require the thread root or a running managed fiber')
    return dispatcher, current


def fiber(f, *args, **kwargs):
    """Register a callable, without running it; return its greenlet handle."""
    dispatcher, _ = _dispatcher()
    return dispatcher.spawn(f, args, kwargs)


def schedule(*, force=False):
    """Drain at the thread root; inside a fiber, yield when eligible."""
    dispatcher, current = _dispatcher()
    if current is dispatcher.owner:
        dispatcher.pump()
    elif dispatcher.ready and (force or monotonic() - dispatcher.last_dispatch >= _slice):
        dispatcher.ready.append(current)
        dispatcher.owner.switch()


def _wait_context(waiter):
    dispatcher, current = _dispatcher()
    if waiter is not None and waiter is not current:
        raise ValueError('waiter must be the current greenlet; call wait inside the intended waiter')
    return dispatcher, current


def wait(*fibers, waiter=None):
    """Wait for managed handles to terminate, not for return values."""
    dispatcher, current = _wait_context(waiter)
    pending = set()
    for task in fibers:
        if not isinstance(task, greenlet) or task not in dispatcher.handles or task is current:
            raise ValueError('wait requires other managed handles from this thread')
        if not task.dead:
            pending.add(task)
    if not pending:
        return
    if current is dispatcher.owner:
        dispatcher.pump(until=pending)
    else:
        dispatcher.blocked[current] = pending
        dispatcher.owner.switch()


def waitmap(f, *rows, waiter=None):
    """Register f(*row) for each row and wait for all of them to terminate."""
    dispatcher, _ = _wait_context(waiter)
    args = [tuple(row) for row in rows]
    wait(*(dispatcher.spawn(f, row, {}) for row in args), waiter=waiter)


def setslice(t=1):
    """Set the minimum age of an unforced yield inside a fiber (seconds)."""
    global _slice
    _slice = t


def setlog(b=True):
    """Control diagnostic switch messages."""
    global _log
    _log = b
