"""A document's worker started by the main process from the server's forkserver (E3.15 S6, #744, D1966), without a
server: ``LinkedWorkerPool`` as a ``DocumentExecutor`` uses it, with a stand-in for the main process's side of the
link that forks the worker as the main process does (``document_process.start_worker``)."""

import asyncio
import functools
import multiprocessing
import os
import time
from concurrent.futures.process import BrokenProcessPool

import process_tools
import pytest

from claudia_server.document_process import start_worker
from claudia_server.document_worker import LinkedWorkerPool
from claudia_server.workers import JobFailed

pytestmark = pytest.mark.skipif(not process_tools.FORKED, reason="only where Python offers a forkserver (D1966)")


def run(scenario):
    @functools.wraps(scenario)
    def test(*args, **kwargs):
        return asyncio.run(scenario(*args, **kwargs))

    return test


class MainSide:
    """What the main process does for a document process's ``worker`` and ``worker_end``."""

    def __init__(self, delay: float = 0.0):
        self.context = multiprocessing.get_context("forkserver")
        self.started: list[int] = []
        self.ended: list[int] = []
        self.delay = delay

    async def call(self, name, address, key):
        assert name == "worker"
        process = await asyncio.to_thread(start_worker, self.context, address, bytes.fromhex(key), 0, "test-worker")
        self.started.append(process.pid)
        await asyncio.sleep(self.delay)  # work: a main process slow to answer
        return process.pid

    def send(self, op, **data):
        assert op == "worker_end"
        self.ended.append(data["pid"])


def fails(text):
    raise ValueError(text)


def broken_xml():
    from lxml import etree

    etree.fromstring(b"<sheetData>")  # XMLSyntaxError, whose error log cannot be pickled (CODE-159)


def sleeps(seconds):
    time.sleep(seconds)  # work: a job that runs long


@run
async def test_a_job_answers_what_it_returns_or_raises_and_the_worker_stays_for_the_next():
    main = MainSide()
    pool = LinkedWorkerPool(main)
    try:
        assert await pool.submit(divmod, 7, 2) == (3, 1)
        with pytest.raises(ValueError, match="bad cell"):
            await pool.submit(fails, "bad cell")
        assert await pool.submit(os.getpid) == main.started[0]
        assert main.started == pool.pids()  # one worker for all three
    finally:
        await pool.stop()
    assert main.ended == main.started  # let go of, and the main process told


@run
async def test_an_error_that_cannot_be_pickled_comes_back_by_its_type_and_message():
    """CODE-159: the worker said "the worker's answer could not be sent" instead of the reader's error."""
    main = MainSide()
    pool = LinkedWorkerPool(main)
    try:
        with pytest.raises(JobFailed) as failed:
            await pool.submit(broken_xml)
        assert failed.value.kind == "lxml.etree.XMLSyntaxError"
        assert "Premature end of data" in str(failed.value)
        assert await pool.submit(divmod, 7, 2) == (3, 1)  # the same worker goes on
    finally:
        await pool.stop()


@run
async def test_a_worker_killed_during_a_job_fails_that_job_and_the_next_starts_a_new_one():
    main = MainSide()
    pool = LinkedWorkerPool(main)
    try:
        job = asyncio.create_task(pool.submit(sleeps, 60))
        while not pool.pids():
            await asyncio.sleep(0.01)
        process_tools.kill(pool.pids()[0])
        async with asyncio.timeout(5):
            with pytest.raises(BrokenProcessPool):
                await job
        assert main.ended == main.started[:1]
        assert await pool.submit(os.getpid) == main.started[1]
    finally:
        await pool.stop()


@run
async def test_kill_ends_a_running_job_and_its_worker_at_once():
    main = MainSide()
    pool = LinkedWorkerPool(main)
    job = asyncio.create_task(pool.submit(sleeps, 60))
    while not pool.pids():
        await asyncio.sleep(0.01)
    [worker] = pool.pids()
    pool.kill()
    async with asyncio.timeout(5):
        with pytest.raises(BrokenProcessPool):
            await job
        while process_tools.alive(worker):  # it ends itself once its connection closes
            await asyncio.sleep(0.01)
    assert pool.pids() == []


@run
async def test_a_worker_that_dies_before_it_connects_fails_the_job_at_once():
    main = MainSide(delay=0.3)  # the worker is killed while the document process still waits for the answer
    pool = LinkedWorkerPool(main)
    job = asyncio.create_task(pool.submit(os.getpid))
    while not main.started:
        await asyncio.sleep(0.001)
    process_tools.kill(main.started[0])
    started = time.perf_counter()
    async with asyncio.timeout(5):
        with pytest.raises(BrokenProcessPool):
            await job
    assert time.perf_counter() - started < 2, "it waited for a worker that was gone"
    assert main.ended == main.started[:1]
    await pool.stop()
