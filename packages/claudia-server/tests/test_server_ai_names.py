"""The names of the ai's parts in the server (E1.18, D1437): each says what kind of thing it is.

``Account.is_ai`` is a yes/no, ``Hub.ai_factory`` makes an ai per document, ``AdminContext.ai_runtime`` is what runs
the models, and ``--ai-model-dir`` names a folder. ``HostedDocument.ai`` (the ai itself) and ``ServerSettings.ai``
(one setting group among ``typeset``, ``render`` and ``security``) keep the plain word.
"""

import dataclasses

import pytest

from claudia_computes import WorkbookModel
from claudia_server.admin_api import AdminContext
from claudia_server.ai import Ai
from claudia_server.apps.computes.methods import computes_methods
from claudia_server.apps.computes.standin import ScriptedEngine
from claudia_server.auth import Account
from claudia_server.cli import build_parser
from claudia_server.hub import Hub, MemoryProvider
from claudia_server.server_settings import ServerSettings


def test_an_account_says_whether_it_is_the_ais():
    assert Account.for_ai().is_ai is True
    assert Account("ann", "owner").is_ai is False
    assert not hasattr(Account("ann", "owner"), "ai")


def test_the_hub_keeps_the_factory_that_makes_the_ai_of_each_document():
    def factory():
        return Ai(ScriptedEngine())

    hub = Hub(MemoryProvider(WorkbookModel), methods=computes_methods, ai_factory=factory)
    assert hub.ai_factory is factory
    assert not hasattr(hub, "ai")


def test_the_admin_context_holds_the_runtime_of_the_ai():
    names = {field.name for field in dataclasses.fields(AdminContext)}
    assert "ai_runtime" in names and "ai" not in names


def test_the_model_folder_is_named_by_what_it_is(tmp_path):
    parser = build_parser()
    assert parser.parse_args(["--ai-model-dir", str(tmp_path)]).ai_model_dir == str(tmp_path)
    assert parser.parse_args([]).ai_model_dir is None


def test_the_other_options_of_the_model_keep_their_names():
    args = build_parser().parse_args(["--ai-device", "CPU", "--ai-max-tokens", "9", "--ai-timeout", "3"])
    assert (args.ai_device, args.ai_max_tokens, args.ai_timeout) == ("CPU", 9, 3.0)


def test_the_old_option_is_refused_and_not_taken_for_a_longer_one(tmp_path, capsys):
    with pytest.raises(SystemExit):
        build_parser().parse_args(["--ai", str(tmp_path)])
    assert "ambiguous" in capsys.readouterr().err


def test_the_settings_group_of_the_ai_keeps_its_place_among_its_siblings():
    names = {field.name for field in dataclasses.fields(ServerSettings)}
    assert {"ai", "typeset", "render", "security"} <= names
