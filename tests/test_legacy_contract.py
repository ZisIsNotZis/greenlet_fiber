"""Cooperative calls retained from the legacy API."""

import unittest

from greenlet_fiber import fiber, schedule, setlog, setslice


class LegacyContract(unittest.TestCase):
    def setUp(self):
        setlog(False)
        self.addCleanup(setlog, True)
        self.addCleanup(setslice, .1)

    def test_basic_readme_shape_and_forwarded_arguments(self):
        seen = []

        def record(item, *, label):
            seen.append((item, label))

        task = fiber(record, 'item', label='keyword')
        self.assertFalse(task.dead)
        self.assertEqual(seen, [])
        self.assertIsNone(schedule())
        self.assertEqual(seen, [('item', 'keyword')])
        self.assertTrue(task.dead)
        self.assertIsNone(schedule(force=True))
        self.assertEqual(len(seen), 1)

    def test_library_slice_and_force_keywords(self):
        seen = []

        def run():
            schedule(force=True)  # no peer required
            seen.append('continued')

        setslice(60)
        task = fiber(run)
        schedule(force=True)
        self.assertEqual(seen, ['continued'])
        self.assertTrue(task.dead)
