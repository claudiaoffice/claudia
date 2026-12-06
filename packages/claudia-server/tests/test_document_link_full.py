"""A document process that stops reading its link must not hold up the main process (E3.15 S5, #709, round 2 Q2).

The main process writes to every document's link from its one event loop. A document stuck in C code that holds the
GIL (or a stopped process) reads nothing; once the pipe is full, a write that waits for room would stop the main loop,
every other document and the watchdog with it. So the main end writes from a thread of its own, through a bounded
queue: sending never waits, and a link whose queue stays full says so (:class:`LinkFull`) instead.
"""

import asyncio
import functools
import multiprocessing
import time

import pytest

from claudia_server.document_link import Link, LinkClosed, LinkFull


def run(scenario):
    @functools.wraps(scenario)
    def test(*args, **kwargs):
        return asyncio.run(scenario(*args, **kwargs))

    return test


@run
async def test_sending_to_a_document_that_reads_nothing_never_waits():
    main_end, nobody_reads = multiprocessing.Pipe()
    main = Link(main_end, trusted_peer=False, most_queued=1 << 20)
    main.start()
    frame = "x" * 4096
    started = time.perf_counter()
    with pytest.raises(LinkFull):
        for _ in range(10_000):  # 40 MB: far past the pipe's own buffer and the queue's limit
            main.send_frame(1, frame)
    assert time.perf_counter() - started < 1.0, "a send waited for the document to read"
    main.close()
    nobody_reads.close()


@run
async def test_what_was_queued_arrives_in_order_once_the_document_reads_again():
    main_end, document_end = multiprocessing.Pipe()
    main = Link(main_end, trusted_peer=False)
    document = Link(document_end, trusted_peer=True)
    got = []
    document.on_frame = lambda frame: got.append(frame.data)
    main.start()
    for number in range(200):
        main.send_frame(1, str(number))
    document.start()  # it starts reading only now
    async with asyncio.timeout(5):
        while len(got) < 200:
            await asyncio.sleep(0.01)
    assert got == [str(number) for number in range(200)]
    main.close()
    document.close()


def test_a_full_link_is_a_closed_link_to_those_who_only_know_closed():
    """Code that handles a closed link (a window marked broken, a beat not sent) handles a full one the same way."""
    assert issubclass(LinkFull, LinkClosed)
