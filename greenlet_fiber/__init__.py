"""Cooperative fibers. The package entry point does not load legacy experiments."""

from ._cooperative import fiber, schedule, setlog, setslice, wait, waitmap

__all__ = ['fiber', 'schedule', 'wait', 'waitmap', 'setslice', 'setlog']
