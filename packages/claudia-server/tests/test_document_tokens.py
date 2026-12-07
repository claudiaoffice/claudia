"""The tokens of heavy jobs across processes (E3.15 S5, #709, D1882; round 1 Q4): the main process holds the
server's, a document process asks for one over its link, and a document process that ends or dies gives back every
token it held."""

import asyncio
import functools
import multiprocessing

from claudia_server.document_calls import LinkedTokens
from claudia_server.document_executor import HeldTokens, LocalTokens
from claudia_server.document_link import Link


def run(scenario):
    @functools.wraps(scenario)
    def test(*args, **kwargs):
        return asyncio.run(scenario(*args, **kwargs))

    return test


def test_what_a_document_process_holds_is_given_back_all_at_once():
    server = LocalTokens(3)
    held = HeldTokens(server)
    assert held.take() and held.take()
    assert server.taken == 2
    held.give_back()
    assert server.taken == 1
    held.give_all()  # its process ended, or died
    assert server.taken == 0
    held.give_back()  # a late "give back" from a process that is gone changes nothing
    assert server.taken == 0


@run
async def test_a_document_process_takes_and_gives_back_the_main_processs_tokens_over_its_link():
    server = LocalTokens(1)
    held = HeldTokens(server)
    main_end, document_end = multiprocessing.Pipe()
    main = Link(
        main_end,
        trusted_peer=False,
        answer=lambda name, _args: held.take() if name == "token" else None,
        on_message=lambda message: held.give_back() if message.get("op") == "token_back" else None,
    )
    document = Link(document_end, trusted_peer=True)
    main.start()
    document.start()
    tokens = LinkedTokens(document)
    assert await tokens.take() is True
    assert await tokens.take() is False  # the server has one, and this document holds it
    tokens.give_back()
    async with asyncio.timeout(5):
        while server.taken:
            await asyncio.sleep(0.01)
    assert await tokens.take() is True
    main.close()
    document.close()
    assert await tokens.take() is False  # the main process is gone: no token, and no wait
