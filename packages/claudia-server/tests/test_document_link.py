"""The link between the main process and a document process (E3.15 S3, D1887): frames pass unread both ways, calls are
answered, and the main process never unpickles what a document process sends."""

import asyncio
import functools
import multiprocessing
import pickle

import pytest

from claudia_server.document_link import (
    CallFailed,
    CallRefused,
    Frame,
    Link,
    LinkClosed,
    decode_text,
    encode_text,
)
from claudia_server.i18n import Message, msg


def run(scenario):
    """A test written as a coroutine, run on an event loop of its own."""

    @functools.wraps(scenario)
    def test(*args, **kwargs):
        return asyncio.run(scenario(*args, **kwargs))

    return test


def _pair(**document_side):
    main_end, document_end = multiprocessing.Pipe()
    return Link(main_end, trusted_peer=False), Link(document_end, trusted_peer=True, **document_side)


async def _until(condition) -> None:
    async with asyncio.timeout(5):
        while not condition():
            await asyncio.sleep(0)


@run
async def test_frames_pass_both_ways_as_they_are():
    main, document = _pair()
    at_main, at_document = [], []
    main.on_frame, document.on_frame = at_main.append, at_document.append
    main.start()
    document.start()
    main.send_frame(7, '{"id":1,"method":"ping"}')
    main.send_frame(8, b"\x00binary")
    document.send_frame(7, "äöü \U0001f600")
    await _until(lambda: len(at_document) == 2 and len(at_main) == 1)
    assert at_document == [Frame(7, '{"id":1,"method":"ping"}'), Frame(8, b"\x00binary")]
    assert at_main == [Frame(7, "äöü \U0001f600")]
    main.close()
    document.close()


@run
async def test_a_call_is_answered_and_its_error_comes_back():
    def answer(name, args):
        if name == "double":
            return args["n"] * 2
        raise CallRefused("hub", "not_found", msg("no document {id!r}", id="x"))

    main, document = _pair(answer=answer)
    main.start()
    document.start()
    assert await main.call("double", n=21) == 42
    with pytest.raises(CallFailed) as failed:
        await main.call("open")
    assert (failed.value.kind, failed.value.code) == ("hub", "not_found")
    said = decode_text(failed.value.message)
    assert isinstance(said, Message)
    assert said == "no document 'x'"
    main.close()
    document.close()


@run
async def test_an_answer_may_be_awaited_first():
    async def answer(_name, args):
        await asyncio.sleep(0)
        return {"got": args["what"]}

    main, document = _pair()
    main.answer = answer
    main.start()
    document.start()
    assert await document.call("font", what="Lato") == {"got": "Lato"}
    main.close()
    document.close()


@run
async def test_a_call_waiting_when_the_other_end_goes_fails():
    gone, arrived = [], asyncio.Event()

    def never(_name, _args):
        arrived.set()
        return asyncio.get_running_loop().create_future()

    main, document = _pair(answer=never)
    main.on_closed = lambda: gone.append(True)
    main.start()
    document.start()
    waiting = asyncio.ensure_future(main.call("never"))
    await asyncio.wait_for(arrived.wait(), 5)  # the call is at the other end, waiting for an answer
    document.close()
    with pytest.raises(LinkClosed):
        await waiting
    await _until(lambda: gone)
    assert gone == [True]
    with pytest.raises(LinkClosed):
        main.send("anything")


@run
async def test_the_main_process_never_unpickles():
    """The key risk of a link that trusts both ways: foreign code run in a document process reaches the main process
    through a pickle. What a document process sends is JSON, and a pickle that comes the other way closes the link."""
    main_end, document_end = multiprocessing.Pipe()
    gone = []
    main = Link(main_end, trusted_peer=False, on_closed=lambda: gone.append(True))
    main.start()
    document_end.send_bytes(b"P" + pickle.dumps({"op": "hello"}))
    await _until(lambda: gone)
    main.close()


@run
async def test_a_document_process_sends_json_and_the_main_process_objects():
    main_end, document_end = multiprocessing.Pipe()
    main = Link(main_end, trusted_peer=False)
    document = Link(document_end, trusted_peer=True)
    main.send("plan", value={1, 2})  # a set: JSON cannot carry it
    assert document_end.recv_bytes()[:1] == b"P"
    document.send("ended", reason="idle")
    assert main_end.recv_bytes()[:1] == b"J"
    with pytest.raises(TypeError):
        document.send("plan", value={1, 2})


def test_text_keeps_its_template():
    assert decode_text(encode_text("plain")) == "plain"
    said = decode_text(encode_text(msg("{n} documents", n=3)))
    assert isinstance(said, Message)
    assert (said.template, said.params) == ("{n} documents", {"n": 3})


def _answered_by_main(answer, cancellable):
    """A pair whose main end answers the document's calls with ``answer``, cancelling those named ``cancellable``."""
    main_end, document_end = multiprocessing.Pipe()
    main = Link(main_end, trusted_peer=False, answer=answer, cancellable=frozenset(cancellable))
    return main, Link(document_end, trusted_peer=True)


@run
async def test_a_call_given_up_is_stopped_where_it_is_answered():
    """D1972: a question the document process gives up is not answered on for nobody."""
    started, stopped = asyncio.Event(), []

    async def answer(name, args):
        started.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            stopped.append(name)
            raise

    main, document = _answered_by_main(answer, {"ai_answer"})
    main.start()
    document.start()
    asking = asyncio.create_task(document.call("ai_answer"))
    await started.wait()
    asking.cancel()
    with pytest.raises(asyncio.CancelledError):
        await asking
    await _until(lambda: stopped)
    assert stopped == ["ai_answer"]
    main.close()
    document.close()


@run
async def test_only_the_calls_named_cancellable_are_stopped():
    """Other calls run to their end (a font being added is not left half done); their answer is dropped."""
    started, finished, go_on = asyncio.Event(), [], asyncio.Event()

    async def answer(name, args):
        started.set()
        await go_on.wait()
        finished.append(name)
        return "done"

    main, document = _answered_by_main(answer, {"ai_answer"})
    main.start()
    document.start()
    asking = asyncio.create_task(document.call("font_add"))
    await started.wait()
    asking.cancel()
    with pytest.raises(asyncio.CancelledError):
        await asking
    go_on.set()
    await _until(lambda: finished)
    assert finished == ["font_add"]
    main.close()
    document.close()


@run
async def test_a_document_process_that_goes_away_stops_its_calls():
    """Its link closes: what it asked is not answered on for nobody."""
    started, stopped = asyncio.Event(), []

    async def answer(name, args):
        started.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            stopped.append(name)
            raise

    main, document = _answered_by_main(answer, {"ai_answer"})
    main.start()
    document.start()
    asking = asyncio.create_task(document.call("ai_answer"))
    await started.wait()
    document.close()
    await _until(lambda: stopped)
    assert stopped == ["ai_answer"]
    with pytest.raises(LinkClosed):
        await asking
    main.close()
