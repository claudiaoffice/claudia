"""A document's executor of heavy jobs (E3.15 S5, #709, D1882, D1883; round 2 of #739): a worker of the document's
own, tokens that bound the heavy jobs of the whole server, a time limit per kind of job, and results that land by
their kind (a snapshot always, a view only if what it read is unchanged)."""

import asyncio
import functools
import os
from concurrent.futures.process import BrokenProcessPool

import executor_jobs
import pytest

from claudia_server.document_executor import DocumentExecutor, LocalTokens, Stale
from claudia_server.server_settings import JobSettings
from claudia_server.workers import PoolBusy


def run(scenario):
    @functools.wraps(scenario)
    def test(*args, **kwargs):
        return asyncio.run(scenario(*args, **kwargs))

    return test


def executor(tokens=None, **settings) -> DocumentExecutor:
    settings = {"wait_seconds": 0.05, **settings}
    return DocumentExecutor(tokens or LocalTokens(4), JobSettings(**settings))


async def until(condition, seconds: float = 20.0) -> None:
    async with asyncio.timeout(seconds):
        while not condition():
            await asyncio.sleep(0.01)


@run
async def test_a_snapshot_runs_in_a_worker_of_its_own_and_lands():
    jobs = executor()
    try:
        assert await jobs.snapshot("export", executor_jobs.add, 2, 3) == 5
        assert await jobs.snapshot("export", executor_jobs.pid) != os.getpid()
    finally:
        await jobs.stop()


@run
async def test_without_a_free_token_a_job_is_refused_at_once():
    tokens = LocalTokens(1)
    assert await tokens.take()  # another document holds the server's only token
    jobs = executor(tokens)
    try:
        with pytest.raises(PoolBusy):
            await asyncio.wait_for(jobs.snapshot("export", executor_jobs.add, 1, 1), 1)
        tokens.give_back()
        assert await jobs.snapshot("export", executor_jobs.add, 1, 1) == 2
        assert tokens.taken == 0  # given back once the job is done
    finally:
        await jobs.stop()


@run
async def test_a_job_past_the_time_limit_of_its_kind_stops_its_worker_and_the_next_job_gets_a_new_one(tmp_path):
    jobs = executor(limits={"export": 0.5})
    try:
        first = await jobs.snapshot("export", executor_jobs.pid)
        with pytest.raises(TimeoutError):
            await jobs.snapshot("export", executor_jobs.wait_for, str(tmp_path / "never"))
        assert await jobs.snapshot("export", executor_jobs.pid) != first
    finally:
        await jobs.stop()


@run
async def test_a_worker_that_dies_fails_only_its_own_job():
    jobs = executor()
    try:
        with pytest.raises(BrokenProcessPool):
            await jobs.snapshot("export", executor_jobs.crash)
        assert await jobs.snapshot("export", executor_jobs.add, 1, 2) == 3
    finally:
        await jobs.stop()


@run
async def test_jobs_wait_their_turn_and_the_time_limit_counts_from_when_a_job_starts(tmp_path):
    """One worker: a job waiting behind a long one is not stopped by its own limit, nor does it stop the long one."""
    jobs = executor(limits={"export": 1.0})
    gate = tmp_path / "gate"
    try:
        long = asyncio.create_task(jobs.snapshot("other", executor_jobs.wait_for, str(gate)))
        await asyncio.sleep(0.3)  # work: the long job takes the worker first
        short = asyncio.create_task(jobs.snapshot("export", executor_jobs.add, 1, 1))
        await asyncio.sleep(1.5)  # must not happen: the export's limit passes while it waits, and it is not stopped
        gate.touch()
        assert await long == "done"
        assert await short == 2
    finally:
        await jobs.stop()


@run
async def test_a_view_lands_only_if_what_it_read_is_unchanged():
    jobs = executor()
    cell = {"A1": 1}
    try:
        assert await jobs.view("formula", executor_jobs.add, 1, 1, inputs=lambda: dict(cell)) == 2

        async def edit_soon():
            await asyncio.sleep(0.01)  # work: the edit comes while the view waits its turn
            cell["A1"] = 2

        edit = asyncio.create_task(edit_soon())
        with pytest.raises(Stale):
            await jobs.view("formula", executor_jobs.add, 1, 1, inputs=lambda: dict(cell))
        await edit
    finally:
        await jobs.stop()


@run
async def test_of_each_kind_of_view_only_the_newest_request_runs():
    jobs = executor(wait_seconds=0.2)
    try:
        older = asyncio.create_task(jobs.view("formula", executor_jobs.add, 1, 1, inputs=lambda: 1))
        await asyncio.sleep(0.05)  # work: the older request waits first
        newer = asyncio.create_task(jobs.view("formula", executor_jobs.add, 2, 2, inputs=lambda: 1))
        with pytest.raises(Stale):
            await older
        assert await newer == 4
        other_kind = jobs.view("outcomes", executor_jobs.add, 3, 3, inputs=lambda: 1)
        assert await other_kind == 6
    finally:
        await jobs.stop()


@run
async def test_a_running_view_whose_inputs_change_is_stopped_with_its_worker(tmp_path):
    """A person's function cannot be interrupted from inside: its worker is stopped (owner, round 1 Q5)."""
    jobs = executor()
    cell = {"A1": 1}
    try:
        running = asyncio.create_task(
            jobs.view("formula", executor_jobs.wait_for, str(tmp_path / "never"), inputs=lambda: dict(cell))
        )
        await until(lambda: jobs.running and jobs.worker_pids())
        worker = jobs.worker_pids()
        cell["A1"] = 2
        jobs.changed()
        with pytest.raises(Stale):
            await asyncio.wait_for(running, 5)
        await until(lambda: jobs.worker_pids() != worker)
    finally:
        await jobs.stop()


@run
async def test_a_snapshot_is_never_stopped_by_a_change(tmp_path):
    jobs = executor()
    gate = tmp_path / "gate"
    try:
        export = asyncio.create_task(jobs.snapshot("export", executor_jobs.wait_for, str(gate)))
        await until(lambda: jobs.running)
        jobs.changed()
        gate.touch()
        assert await export == "done"
    finally:
        await jobs.stop()


@run
async def test_a_worker_without_work_ends_after_a_while_and_the_next_job_starts_one():
    jobs = executor(idle_seconds=0.3)
    try:
        first = await jobs.snapshot("export", executor_jobs.pid)
        assert jobs.worker_pids() == [first]
        await until(lambda: not jobs.worker_pids(), 5)
        await until(lambda: not _alive(first), 10)
        assert await jobs.snapshot("export", executor_jobs.pid) != first
    finally:
        await jobs.stop()


@run
async def test_stopping_ends_the_worker():
    jobs = executor()
    pid = await jobs.snapshot("export", executor_jobs.pid)
    await jobs.stop()
    await until(lambda: not _alive(pid), 5)


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def test_job_settings_are_checked():
    assert JobSettings().checked().heavy_jobs >= 2
    for bad in ({"heavy_jobs": 0}, {"wait_seconds": -1}, {"idle_seconds": 0}, {"limits": {"export": 0}}):
        with pytest.raises(ValueError):
            JobSettings(**bad).checked()
