"""Integration assertions through the user-facing package entry point only."""

from importlib.util import find_spec
import sys
import threading
import unittest

from greenlet import GreenletExit, greenlet
from greenlet_fiber import fiber, schedule, setlog, setslice, wait, waitmap


class Cooperative(unittest.TestCase):
    def setUp(self):
        setlog(False)
        self.addCleanup(setlog, True)
        self.addCleanup(setslice, .1)

    def test_public_import_does_not_load_experiments(self):
        for name in ('fibers', 'wraps', 'injects'):
            self.assertNotIn(f'greenlet_fiber.{name}', sys.modules)
            self.assertIsNone(find_spec(f"greenlet_fiber.{name}"))
        for name in ('setpreemptive', 'wrap', 'inject'):
            self.assertFalse(hasattr(sys.modules['greenlet_fiber'], name))
        with self.assertRaises(TypeError):
            schedule(finish=None)
        with self.assertRaises(TypeError):
            schedule(None)

    def test_slice_suppresses_ordinary_yield_but_force_switches(self):
        setslice(float('inf'))
        seen = []

        def first():
            seen.append('before')
            schedule()
            seen.append('gated')
            schedule(force=True)
            seen.append('resumed')

        a = fiber(first)
        b = fiber(seen.append, 'peer')
        schedule()
        self.assertEqual(seen, ['before', 'gated', 'peer', 'resumed'])
        self.assertTrue(a.dead and b.dead)
        third = fiber(seen.append, 'fresh drain')
        schedule()  # root drains again even with an infinite in-fiber slice
        self.assertTrue(third.dead)
        self.assertEqual(seen[-1], 'fresh drain')

    def test_zero_slice_can_yield_without_force(self):
        setslice(0)
        seen = []

        def first():
            seen.append('before')
            schedule()
            seen.append('after')

        a = fiber(first)
        b = fiber(seen.append, 'peer')
        schedule()
        self.assertEqual(seen, ['before', 'peer', 'after'])
        self.assertTrue(a.dead and b.dead)

    def test_wait_stays_blocked_across_dependency_yield(self):
        setslice(float('inf'))  # wait must not be subject to the slice gate
        seen = []

        def waiter():
            seen.append('waiting')
            wait(b, b, c, waiter=a)
            seen.append(('resumed', b.dead, c.dead))
            wait(b, c)  # already dead
            wait()  # no dependencies

        def dependency():
            seen.append('dep yields')
            schedule(force=True)
            seen.append('dep finishes')

        a = fiber(waiter)
        b = fiber(dependency)
        c = fiber(seen.append, 'peer finishes')
        schedule()
        self.assertEqual(seen, ['waiting', 'dep yields', 'peer finishes', 'dep finishes',
                                ('resumed', True, True)])
        self.assertTrue(a.dead and b.dead and c.dead)
        self.assertIsNone(schedule())

    def test_root_wait_stops_at_targets_then_drains_nested_work(self):
        seen = []
        children = []

        def target():
            children.append(fiber(seen.append, 'nested'))
            seen.append('target')

        a = fiber(target)
        wait(a, a, waiter=greenlet.getcurrent())
        self.assertTrue(a.dead)
        self.assertFalse(children[0].dead)
        self.assertEqual(seen, ['target'])
        wait(a)
        self.assertEqual(seen, ['target'])
        schedule()
        self.assertEqual(seen, ['target', 'nested'])
        self.assertTrue(children[0].dead)

    def test_waitmap_from_root_and_fiber(self):
        seen = []

        def record(n, word):
            seen.append((n, word))

        self.assertIsNone(waitmap(record, (1, 'root'), (2, 'root')))

        def parent():
            waitmap(record, (3, 'fiber'), (4, 'fiber'))
            seen.append('resumed')

        task = fiber(parent)
        schedule()
        self.assertTrue(task.dead)
        self.assertEqual(seen, [(1, 'root'), (2, 'root'), (3, 'fiber'), (4, 'fiber'), 'resumed'])

    def test_exception_reaches_caller_and_second_drain_resumes_waiter(self):
        failure = ValueError('application error')
        seen = []

        def waiter():
            wait(failed)
            seen.append(('waiter', failed.dead))

        def broken():
            raise failure

        a = fiber(waiter)
        failed = fiber(broken)
        c = fiber(seen.append, 'queued')
        with self.assertRaises(ValueError) as raised:
            schedule()
        self.assertIs(raised.exception, failure)
        self.assertTrue(failed.dead)
        self.assertFalse(a.dead or c.dead)
        self.assertEqual(seen, [])
        schedule()
        self.assertTrue(a.dead and c.dead)
        self.assertEqual(seen, ['queued', ('waiter', True)])

    def test_greenlet_exit_terminates_without_propagating(self):
        seen = []

        def waiter():
            wait(target)
            seen.append(target.dead)

        def exit_task():
            raise GreenletExit()

        a = fiber(waiter)
        target = fiber(exit_task)
        self.assertIsNone(schedule())
        self.assertEqual(seen, [True])
        self.assertTrue(a.dead and target.dead)

    def test_root_wait_reports_exception_and_can_retry_target(self):
        seen = []
        failure = LookupError('unrelated task failed')

        def broken():
            raise failure

        failed = fiber(broken)
        target = fiber(seen.append, 'target')
        with self.assertRaises(LookupError) as raised:
            wait(target)
        self.assertIs(raised.exception, failure)
        self.assertTrue(failed.dead)
        self.assertFalse(target.dead)
        self.assertEqual(seen, [])
        wait(target)
        self.assertTrue(target.dead)
        self.assertEqual(seen, ['target'])

    def test_rejections_do_not_register_or_block_work(self):
        seen = []

        def run():
            with self.assertRaisesRegex(ValueError, 'other managed'):
                wait(task)
            seen.append('continued')

        task = fiber(run)
        with self.assertRaisesRegex(ValueError, 'current greenlet'):
            waitmap(seen.append, ('must not run',), waiter=task)
        with self.assertRaisesRegex(ValueError, 'other managed'):
            wait(task, greenlet(lambda: None))
        with self.assertRaisesRegex(RuntimeError, 'thread root'):
            greenlet(schedule).switch()
        schedule()
        self.assertTrue(task.dead)
        self.assertEqual(seen, ['continued'])

    def test_cycle_is_reported_and_dispatchers_do_not_cross_threads(self):
        outcomes = []
        root_task = fiber(lambda: None)

        def other_thread():
            try:
                wait(root_task)
            except ValueError:
                outcomes.append('foreign rejected')
            a = fiber(lambda: wait(b))
            b = fiber(lambda: wait(a))
            for drain in (lambda: wait(a), schedule):
                try:
                    drain()
                except RuntimeError as exc:
                    outcomes.append(('blocked', 'remain blocked' in str(exc), a.dead, b.dead))
            unrelated = fiber(outcomes.append, 'thread work')
            wait(unrelated)
            outcomes.append(unrelated.dead)

        thread = threading.Thread(target=other_thread)
        thread.start()
        thread.join()
        self.assertEqual(outcomes, ['foreign rejected', ('blocked', True, False, False),
                                    ('blocked', True, False, False), 'thread work', True])
        self.assertFalse(root_task.dead)
        schedule()
        self.assertTrue(root_task.dead)

    def test_root_and_two_waiters_share_targets(self):
        seen = []

        def consumer(label):
            wait(first, last)
            seen.append((label, first.dead, last.dead))

        a = fiber(consumer, 'a')
        b = fiber(consumer, 'b')
        first = fiber(schedule, force=True)
        last = fiber(seen.append, 'last')
        wait(first, last, first)
        self.assertEqual(seen, ['last'])
        self.assertTrue(first.dead and last.dead)
        self.assertFalse(a.dead or b.dead)
        schedule()
        self.assertCountEqual(seen[1:], [('a', True, True), ('b', True, True)])
        self.assertTrue(a.dead and b.dead)
