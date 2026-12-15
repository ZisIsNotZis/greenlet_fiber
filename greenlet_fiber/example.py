"""Run with python -I -m greenlet_fiber.example."""

from greenlet_fiber import fiber, schedule, setlog, wait


def main():
    setlog(False)
    events = []

    def consumer():
        events.append('consumer: waiting')
        wait(job)
        assert job.dead
        events.append('consumer: dependency ended')

    def producer():
        events.append('producer: yielding')
        schedule(force=True)
        events.append('producer: resumed and returning')

    def fail():
        raise ValueError('example task failed')

    consumer_handle = fiber(consumer)
    job = fiber(producer)
    peer = fiber(events.append, 'peer: ran during yield')
    failed = fiber(fail)
    remaining = fiber(events.append, 'later: drained')
    assert not events  # registration alone does no work

    try:
        schedule()
    except ValueError as error:
        assert str(error) == 'example task failed'
        events.append(f'caller: caught {error}')
    else:
        raise AssertionError('schedule must surface the task exception')
    assert failed.dead and not job.dead and not consumer_handle.dead
    assert not remaining.dead

    schedule()
    assert all(task.dead for task in (consumer_handle, job, peer, failed, remaining))
    assert events == [
        'consumer: waiting',
        'producer: yielding',
        'peer: ran during yield',
        'caller: caught example task failed',
        'later: drained',
        'producer: resumed and returning',
        'consumer: dependency ended',
    ], events
    print(*events, 'all handles terminated', sep='\n')


if __name__ == '__main__':
    main()
