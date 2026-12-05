"""How much memory one import may take, and what a file may unpack to where that cannot be capped (SEC-19, D2017)."""

import asyncio
import sys

import pytest

from claudia_opc_io import DEFAULT_LIMITS
from claudia_server.memory_cap import TooMuchMemory, package_limits, within_memory
from claudia_server.workers import WorkerPool

MIB = 2**20
linux = pytest.mark.skipif(
    not sys.platform.startswith("linux"), reason="only Linux holds a process to an address space"
)


def _take(mib):
    return len(bytearray(mib * MIB))


@linux
def test_a_task_that_needs_too_much_is_stopped_and_the_worker_then_has_its_memory_back():
    async def scenario():
        pool = WorkerPool(max_workers=1)
        try:
            with pytest.raises(TooMuchMemory):
                await pool.submit(within_memory, 64 * MIB, _take, 256)
            assert await pool.submit(_take, 256) == 256 * MIB, "the limit is gone after the task"
            assert await pool.submit(within_memory, 512 * MIB, _take, 256) == 256 * MIB
        finally:
            await pool.stop()

    asyncio.run(scenario())


@pytest.mark.parametrize(("platform", "capped"), [("linux", True), ("darwin", False), ("win32", False)])
def test_a_file_may_unpack_to_less_where_memory_cannot_be_capped(platform, capped):
    limits = package_limits(platform)
    assert (limits == DEFAULT_LIMITS) == capped
    assert limits.max_part_bytes <= DEFAULT_LIMITS.max_part_bytes
    assert limits.max_total_bytes <= DEFAULT_LIMITS.max_total_bytes
