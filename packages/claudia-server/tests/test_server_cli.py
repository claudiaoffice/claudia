"""The command line: what it refuses, and what it prepares."""

import pytest

from claudia_core import Document, MemoryStore
from claudia_creates import SlideModel
from claudia_server.auth import Account
from claudia_server.cli import UsageError, load_model, make_plan
from claudia_server.protocol import PROTOCOL_VERSION, Context, Limits


def plan(*args, tmp_path):
    return make_plan([*args, "--state-dir", str(tmp_path)])


def test_the_default_plan_is_encrypted_and_local(tmp_path):
    result = plan(tmp_path=tmp_path)
    options = result.uvicorn_options
    assert options["host"] == "127.0.0.1" and options["ssl_certfile"].endswith("cert.pem")
    assert any("fingerprint SHA256:" in line for line in result.banner)
    assert any("no web app" in line for line in result.banner)


def test_no_tls_says_so_loudly(tmp_path):
    result = plan("--no-tls", tmp_path=tmp_path)
    assert "ssl_certfile" not in result.uvicorn_options
    assert any(line.startswith("WARNING: no TLS") for line in result.banner)


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["--no-tls", "--tls-cert", "a.pem"], "contradict"),
        (["--no-tls", "--redirect-port", "8080"], "needs TLS"),
        (["--tls-cert", "a.pem"], "go together"),
        (["--port", "0"], "--port"),
        (["--model", "nonsense"], "module:Class"),
        (["--model", "no_such_module:Thing"], "cannot load the model"),
        (["--web", "/nonexistent"], "built web app"),
    ],
)
def test_impossible_options_are_refused_with_a_reason(tmp_path, args, message):
    with pytest.raises(UsageError, match=message):
        plan(*args, tmp_path=tmp_path)


def test_the_model_is_loaded_by_name():
    from claudia_core.testing import ListModel

    assert load_model("claudia_core.testing:ListModel") is ListModel


def test_a_folder_makes_the_store_persistent_and_sealed_with_one_place_per_app(tmp_path):
    result = plan("--no-tls", "--dir", str(tmp_path / "data"), tmp_path=tmp_path)
    assert any("encrypted" in line and "NOT" not in line for line in result.banner)
    assert all((tmp_path / "data" / app / "docs").is_dir() for app in ("computes", "composes", "creates"))
    result.close()


def test_a_server_of_one_model_keeps_its_documents_where_it_always_did(tmp_path):
    result = plan("--no-tls", "--model", "claudia_composes:TextModel", "--dir", str(tmp_path / "d"), tmp_path=tmp_path)
    assert (tmp_path / "d" / "docs").is_dir() and not (tmp_path / "d" / "composes").exists()
    assert result.app.state.suite.apps == ("composes",)
    result.close()


def test_the_old_plain_store_must_be_asked_for_by_name_and_says_what_it_is(tmp_path):
    result = plan("--no-tls", "--plain-dir", str(tmp_path / "data"), tmp_path=tmp_path)
    assert any("NOT encrypted" in line for line in result.banner)
    assert (tmp_path / "data" / "computes" / "docs").is_dir()
    result.close()


def test_a_sealed_and_a_plain_folder_cannot_both_be_asked_for(tmp_path):
    with pytest.raises(UsageError, match="--dir"):
        plan("--no-tls", "--dir", str(tmp_path / "a"), "--plain-dir", str(tmp_path / "b"), tmp_path=tmp_path)


def test_the_server_really_seals_what_a_folder_receives(tmp_path):
    from starlette.testclient import TestClient

    folder = tmp_path / "data"
    result = plan("--no-tls", "--dir", str(folder), tmp_path=tmp_path)
    with TestClient(result.app) as client, client.websocket_connect("/api/composes/docs/plan/ws") as ws:
        hello = {"user": "Annabelle", "password": "Correct-Horse-9", "create": True, "protocol": PROTOCOL_VERSION}
        ws.send_json({"id": 1, "method": "hello", "params": hello})
        assert ws.receive_json()["ok"]
    files = sorted(p.name for p in (folder / "composes" / "docs").iterdir())
    assert files == ["plan.claudia", "plan.claudia.journal"]
    result.close()


def test_listing_can_be_switched_off_from_the_command_line(tmp_path):
    from starlette.testclient import TestClient

    on = TestClient(plan("--no-tls", tmp_path=tmp_path).app)
    off = TestClient(plan("--no-tls", "--no-list", tmp_path=tmp_path).app)
    assert on.get("/api/docs").status_code == 200 and off.get("/api/docs").status_code == 404


def test_a_workbook_server_offers_the_spreadsheet_methods_and_others_do_not(tmp_path):
    from starlette.testclient import TestClient

    def methods(*extra):
        client = TestClient(plan("--no-tls", *extra, tmp_path=tmp_path).app)
        return set(client.get("/api/protocol").json()["methods"])

    assert {"cells", "set_cells", "sheets"} <= methods()
    assert "cells" not in methods("--model", "claudia_core.testing:ListModel")


def test_a_text_server_offers_the_text_methods_and_the_text_ai(tmp_path):
    import asyncio

    from starlette.testclient import TestClient

    served = plan("--no-tls", "--model", "claudia_composes:TextModel", tmp_path=tmp_path)
    methods = set(TestClient(served.app).get("/api/protocol").json()["methods"])
    assert {"paragraphs", "replace_text", "propose"} <= methods and "cells" not in methods

    async def users():
        return (await served.app.state.hub.open("x", create=True)).users()

    assert asyncio.run(users()) == ["ai"]


def test_workbooks_get_the_stand_in_ai_unless_switched_off(tmp_path):
    import asyncio

    async def users(*extra):
        hosted = await plan("--no-tls", *extra, tmp_path=tmp_path).app.state.hub.open("x", create=True)
        return hosted.users()

    assert asyncio.run(users()) == ["ai"]
    assert asyncio.run(users("--no-ai")) == []


# ---------------------------------------------------------------- the ai with a language model (E7.1)
@pytest.fixture
def model_folder(tmp_path):
    folder = tmp_path / "qwen-ov"
    folder.mkdir()
    (folder / "openvino_model.xml").write_text("<net/>")
    return folder


@pytest.fixture
def fake_model(monkeypatch):
    """Stands in for OpenVinoModel: remembers how it was made, answers by echoing the question."""
    from claudia_ai.testing import FakeModel

    made = []

    def make(path, device, **options):
        model = FakeModel(lambda messages: "I heard: " + messages[-1]["content"])
        model.name = f"{path} on {device}"
        made.append((str(path), device))
        return model

    monkeypatch.setattr("claudia_server.admin_api.OpenVinoModel", make)
    return made


def test_a_model_is_loaded_at_start_up_and_named_in_the_banner(tmp_path, model_folder, fake_model):
    result = plan("--no-tls", "--ai-model-dir", str(model_folder), "--ai-device", "NPU", tmp_path=tmp_path)
    assert fake_model == [(str(model_folder), "NPU")]
    assert any('user "ai"' in line and "NPU" in line for line in result.banner)
    result.close()


def test_the_gpu_is_the_default_device(tmp_path, model_folder, fake_model):
    plan("--no-tls", "--ai-model-dir", str(model_folder), tmp_path=tmp_path).close()
    assert fake_model[0][1] == "GPU"


def test_a_model_that_cannot_be_loaded_stops_the_server_with_the_reason(tmp_path):
    with pytest.raises(UsageError, match=r"--ai-model-dir: .* is not a folder"):
        plan("--no-tls", "--ai-model-dir", str(tmp_path / "missing"), tmp_path=tmp_path)


@pytest.mark.parametrize("option", ["--ai-max-tokens", "--ai-timeout"])
def test_the_limits_must_be_positive(tmp_path, model_folder, fake_model, option):
    with pytest.raises(UsageError, match="must be positive"):
        plan("--no-tls", "--ai-model-dir", str(model_folder), option, "0", tmp_path=tmp_path)


def test_a_model_and_no_ai_contradict_each_other(tmp_path, model_folder, fake_model):
    with pytest.raises(UsageError, match="contradict"):
        plan("--no-tls", "--ai-model-dir", str(model_folder), "--no-ai", tmp_path=tmp_path)


def test_a_model_for_documents_the_ai_does_not_know_is_refused(tmp_path, model_folder, fake_model):
    with pytest.raises(UsageError, match="does not know documents of this kind"):
        plan(
            "--no-tls",
            "--ai-model-dir",
            str(model_folder),
            "--model",
            "claudia_core.testing:ListModel",
            tmp_path=tmp_path,
        )


def test_the_first_replies_of_the_model_arrive_in_the_chat_over_a_real_socket(tmp_path, model_folder, fake_model):
    from starlette.testclient import TestClient
    from test_server_app import Peer

    result = plan("--no-tls", "--ai-model-dir", str(model_folder), tmp_path=tmp_path)
    with TestClient(result.app) as client:
        peer = Peer(client, create=True)
        assert peer.request("chat", {"text": "@ai hello"})["ok"]
        while not any(f.get("event") == "chat" and f["data"]["author"] == "ai" for f in peer.pushed):
            frame = peer.socket.receive_json()
            peer.pushed.append(frame)
        reply = next(f["data"] for f in peer.pushed if f.get("event") == "chat" and f["data"]["author"] == "ai")
        assert (reply["to"], reply["text"]) == ("ann", "I heard: hello")
        peer.close()
    result.close()


CREATES = ["--model", "claudia_creates:SlideModel"]


def test_a_presentation_server_offers_the_slide_methods(tmp_path):
    from starlette.testclient import TestClient

    client = TestClient(plan("--no-tls", *CREATES, tmp_path=tmp_path).app)
    assert {"slides", "slide", "add_object", "shapes"} <= set(client.get("/api/protocol").json()["methods"])
    assert client.get("/api/docs").json()["app"] == "creates"


def test_shape_folders_extend_the_library(tmp_path):
    shapes = tmp_path / "my-shapes"
    shapes.mkdir()
    (shapes / "bar.json").write_text(
        '{"format": 1, "id": "bar", "name": "Bar", "path": "M0 0 L100 0 L100 100 L0 100 Z"}'
    )
    (shapes / "broken.json").write_text("{ not json")
    result = plan("--no-tls", *CREATES, "--shapes", str(shapes), tmp_path=tmp_path)
    assert any("shapes:" in line and "bar" in line for line in result.banner)
    assert any("broken.json" in line for line in result.banner), "a file that cannot be read is named, not ignored"
    methods = result.app.state.hub.methods
    context = Context(Document(SlideModel.empty(), store=MemoryStore()), Account("ann", "owner"), Limits())
    assert "bar" in [shape["id"] for shape in methods.dispatch(context, "shapes", None)["library"]]


def test_the_shape_folder_must_exist_and_belongs_to_presentations(tmp_path):
    with pytest.raises(UsageError, match="not a folder"):
        plan(*CREATES, "--shapes", str(tmp_path / "missing"), tmp_path=tmp_path)
    with pytest.raises(UsageError, match="presentations"):
        plan("--apps", "computes,composes", "--shapes", str(tmp_path), tmp_path=tmp_path)
    with pytest.raises(UsageError, match="presentations"):
        plan("--model", "claudia_composes:TextModel", "--shapes", str(tmp_path), tmp_path=tmp_path)


# ------------------------------------------------------------------------ SEC-01: the names a server answers to
def status(app, base_url, path="/api/health"):
    from starlette.testclient import TestClient

    return TestClient(app, base_url=base_url).get(path).status_code


def test_the_server_answers_only_to_this_computer_by_default(tmp_path):
    app = plan("--no-tls", tmp_path=tmp_path).app
    assert status(app, "http://localhost:8765") == 200
    assert status(app, "http://127.0.0.1:8765") == 200
    assert status(app, "http://evil.example:8765") == 403


@pytest.mark.parametrize("extra", [["--allow-host", "claudia.example.org"], ["--tls-name", "claudia.example.org"]])
def test_names_given_on_the_command_line_are_answered(tmp_path, extra):
    app = plan(*extra, tmp_path=tmp_path).app
    assert status(app, "http://claudia.example.org") == 200
    assert status(app, "http://other.example.org") == 403


def test_the_name_the_server_binds_to_is_answered(tmp_path):
    app = plan("--host", "claudia.example.org", tmp_path=tmp_path).app
    assert status(app, "http://claudia.example.org") == 200


def test_the_name_this_computer_goes_by_is_answered_and_asking_for_it_needs_no_dns(tmp_path, monkeypatch):
    def no_dns():
        raise AssertionError("finding the fully qualified name can wait for a DNS server for seconds")

    monkeypatch.setattr("socket.gethostname", lambda: "nas")
    monkeypatch.setattr("socket.getfqdn", no_dns)
    app = plan("--no-tls", tmp_path=tmp_path).app
    assert status(app, "http://nas:8765") == 200
    assert status(app, "http://nas.home.example:8765") == 403, "a longer name is added with --allow-host"


def test_a_bad_allow_host_is_refused_with_a_reason(tmp_path):
    with pytest.raises(UsageError, match="--allow-host"):
        plan("--no-tls", "--allow-host", "evil.example/path", tmp_path=tmp_path)


def test_the_banner_says_what_the_server_answers_to(tmp_path):
    result = plan("--no-tls", "--allow-host", "claudia.example.org", tmp_path=tmp_path)
    line = next(line for line in result.banner if line.startswith("answers to"))
    assert "claudia.example.org" in line and "localhost" in line and "--allow-host" in line


# --------------------------------------------------------------- SEC-07: no clear text where others can listen
@pytest.mark.parametrize("host", ["0.0.0.0", "::", "192.168.1.20", "claudia.example.org"])
def test_plain_text_is_refused_on_an_address_others_can_reach(tmp_path, host):
    with pytest.raises(UsageError, match="--behind-proxy"):
        plan("--no-tls", "--host", host, tmp_path=tmp_path)


@pytest.mark.parametrize("host", ["127.0.0.1", "127.0.0.2", "::1", "localhost"])
def test_plain_text_is_fine_on_this_computer(tmp_path, host):
    assert plan("--no-tls", "--host", host, tmp_path=tmp_path).uvicorn_options["host"] == host


def test_behind_a_proxy_plain_text_is_allowed_on_any_address_and_the_banner_warns(tmp_path):
    result = plan("--no-tls", "--host", "0.0.0.0", "--behind-proxy", tmp_path=tmp_path)
    assert result.uvicorn_options["host"] == "0.0.0.0"
    assert any(line.startswith("WARNING: no TLS") and "proxy" in line for line in result.banner)


# ------------------------------------------------------------ D1275: who a person is behind a proxy
def test_one_proxy_is_trusted_by_default_behind_a_proxy_and_the_banner_says_how_people_are_counted(tmp_path):
    result = plan("--no-tls", "--host", "0.0.0.0", "--behind-proxy", tmp_path=tmp_path)
    assert any("X-Forwarded-For" in line and "1 proxy" in line for line in result.banner)


def test_the_number_of_trusted_proxies_can_be_set(tmp_path):
    result = plan("--no-tls", "--host", "0.0.0.0", "--behind-proxy", "--proxy-hops", "2", tmp_path=tmp_path)
    assert any("X-Forwarded-For" in line and "2 proxy" in line for line in result.banner)


def test_zero_trusted_proxies_says_that_everybody_is_one_address(tmp_path):
    result = plan("--no-tls", "--host", "0.0.0.0", "--behind-proxy", "--proxy-hops", "0", tmp_path=tmp_path)
    assert any("one wait or cap for everybody" in line for line in result.banner)


def test_without_a_proxy_there_is_no_header_to_trust(tmp_path):
    with pytest.raises(UsageError, match="--proxy-hops"):
        plan("--proxy-hops", "1", tmp_path=tmp_path)


def test_a_negative_number_of_proxies_is_refused(tmp_path):
    with pytest.raises(UsageError, match="negative"):
        plan("--no-tls", "--host", "0.0.0.0", "--behind-proxy", "--proxy-hops", "-1", tmp_path=tmp_path)


def test_behind_proxy_means_nothing_when_the_server_encrypts(tmp_path):
    with pytest.raises(UsageError, match="--behind-proxy"):
        plan("--behind-proxy", tmp_path=tmp_path)


def test_encryption_is_still_the_default_on_every_address(tmp_path):
    result = plan("--host", "0.0.0.0", tmp_path=tmp_path)
    assert result.uvicorn_options["ssl_certfile"].endswith("cert.pem")


# ------------------------------------------------------------------------------- SEC-02: limits and the secret
def test_the_caps_are_set_from_the_command_line(tmp_path):
    hub = plan("--no-tls", "--max-documents", "3", tmp_path=tmp_path).app.state.hub
    assert hub.max_documents == 3


@pytest.mark.parametrize("option", ["--max-documents", "--max-waiting", "--max-waiting-per-address"])
def test_a_cap_must_be_a_positive_number(tmp_path, option):
    with pytest.raises(UsageError, match=option):
        plan("--no-tls", option, "0", tmp_path=tmp_path)


SECRET = "a-long-secret-nobody-guesses-1234"


def listing(app, **headers):
    from starlette.testclient import TestClient

    return TestClient(app).get("/api/docs", headers=headers).status_code


def test_an_access_secret_can_come_from_a_file(tmp_path):
    secret_file = tmp_path / "secret"
    secret_file.write_text(SECRET + "\n")
    result = plan("--no-tls", "--access-secret-file", str(secret_file), tmp_path=tmp_path)
    assert listing(result.app) == 401 and listing(result.app, Authorization=f"Bearer {SECRET}") == 200
    assert any("access secret" in line for line in result.banner)
    assert not any(SECRET in line for line in result.banner), "the secret is never printed"


def test_an_access_secret_can_come_from_the_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDIA_ACCESS_SECRET", SECRET)
    app = plan("--no-tls", tmp_path=tmp_path).app
    assert listing(app) == 401 and listing(app, Authorization=f"Bearer {SECRET}") == 200


def test_the_file_wins_over_the_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDIA_ACCESS_SECRET", "x" * 32)
    secret_file = tmp_path / "secret"
    secret_file.write_text(SECRET)
    app = plan("--no-tls", "--access-secret-file", str(secret_file), tmp_path=tmp_path).app
    assert listing(app, Authorization=f"Bearer {SECRET}") == 200


def test_a_missing_or_weak_secret_is_refused_with_a_reason(tmp_path):
    with pytest.raises(UsageError, match="--access-secret-file"):
        plan("--no-tls", "--access-secret-file", str(tmp_path / "nothing"), tmp_path=tmp_path)
    weak = tmp_path / "weak"
    weak.write_text("short\n")
    with pytest.raises(UsageError, match="at least"):
        plan("--no-tls", "--access-secret-file", str(weak), tmp_path=tmp_path)


def test_an_empty_secret_stops_the_server_instead_of_leaving_it_open(tmp_path, monkeypatch):
    """A variable that is set but empty (an unset value in a compose file), or an empty file, is not "no secret"."""
    empty = tmp_path / "empty"
    empty.write_text("\n")
    with pytest.raises(UsageError, match="at least"):
        plan("--no-tls", "--access-secret-file", str(empty), tmp_path=tmp_path)
    monkeypatch.setenv("CLAUDIA_ACCESS_SECRET", "")
    with pytest.raises(UsageError, match="at least"):
        plan("--no-tls", tmp_path=tmp_path)
    monkeypatch.setenv("CLAUDIA_ACCESS_SECRET", "short")
    with pytest.raises(UsageError, match="at least"):
        plan("--no-tls", tmp_path=tmp_path)


def test_no_secret_means_nothing_changes(tmp_path):
    assert listing(plan("--no-tls", tmp_path=tmp_path).app) == 200


# ------------------------------------------------------------------------------- the settings pages (admin.py)
def web(tmp_path):
    folder = tmp_path / "web"
    folder.mkdir()
    (folder / "index.html").write_text("<!doctype html>", encoding="utf-8")
    return str(folder)


def code_in(banner):
    return next(line.split()[-1] for line in banner if line.startswith("  setup code"))


def test_a_fresh_server_says_its_setup_code_on_loopback_too(tmp_path):
    """D1370: every server asks for the code, the desktop's own included."""
    result = plan(tmp_path=tmp_path / "state")
    assert any("no administrator yet" in line for line in result.banner)
    code = code_in(result.banner)
    assert (tmp_path / "state" / "admin" / "setup-code").read_text(encoding="utf-8") == f"{code}\n"
    assert not any("or open" in line for line in result.banner)  # no web app, no link


def test_the_link_leads_to_the_settings_pages_of_this_server(tmp_path):
    result = plan("--no-tls", "--port", "8791", "--web", web(tmp_path), tmp_path=tmp_path / "state")
    code = code_in(result.banner)
    assert f"  or open      http://127.0.0.1:8791/admin#setup={code}" in result.banner


def test_behind_a_proxy_the_link_uses_the_servers_name_https_and_no_port(tmp_path):
    result = plan(
        "--no-tls",
        "--host",
        "0.0.0.0",
        "--behind-proxy",
        "--allow-host",
        "claudia.example.org",
        "--web",
        web(tmp_path),
        tmp_path=tmp_path / "state",
    )
    code = code_in(result.banner)
    assert f"  or open      https://claudia.example.org/admin#setup={code}" in result.banner


def test_the_setup_code_of_the_banner_is_the_one_setup_asks_for(tmp_path):
    from starlette.testclient import TestClient

    result = plan("--no-tls", tmp_path=tmp_path)
    code = code_in(result.banner)
    with TestClient(result.app) as client:
        assert client.get("/api/admin/status").json()["setup_code"] is True
        body = {"name": "tobi", "password": "correct horse battery"}
        assert client.post("/api/admin/setup", json={**body, "code": "0000-0000-0000"}).status_code == 403
        assert client.post("/api/admin/setup", json={**body, "code": code}).status_code == 200


def test_a_server_on_loopback_behind_a_proxy_counts_as_exposed(tmp_path):
    from starlette.testclient import TestClient

    result = plan("--no-tls", "--behind-proxy", tmp_path=tmp_path)
    with TestClient(result.app) as client:
        assert client.get("/api/admin/status").json()["exposed"] is True


def _two_administrators(state_dir):
    from claudia_server.admin import AdminDirectory
    from claudia_server.server_settings import save_admins

    admins = AdminDirectory(cost=2**4)
    admins.add("anna", "correct horse battery", added="2026-11-01T00:00:00Z")
    admins.add("ben", "correct horse battery", added="2026-11-02T00:00:00Z")
    save_admins(state_dir, admins)


def test_reset_administrators_removes_them_says_so_and_makes_a_code(tmp_path):
    _two_administrators(tmp_path)
    result = plan("--no-tls", "--reset-administrators", tmp_path=tmp_path)
    assert any(line.startswith("administrators reset: anna, ben removed") for line in result.banner)
    assert code_in(result.banner)


def test_admin_names_the_first_administrator_from_a_password_file_or_the_environment(tmp_path, monkeypatch):
    from starlette.testclient import TestClient

    secret = tmp_path / "password"
    secret.write_text("correct horse battery\n", encoding="utf-8")
    result = plan("--no-tls", "--admin", "anna", "--admin-password-file", str(secret), tmp_path=tmp_path / "a")
    assert "administrators: anna (named at start with --admin)" in result.banner
    with TestClient(result.app) as client:
        assert client.get("/api/admin/status").json()["setup_code"] is False
        login = {"name": "anna", "password": "correct horse battery"}
        assert client.post("/api/admin/login", json=login).status_code == 200

    monkeypatch.setenv("CLAUDIA_ADMIN", "ben")
    monkeypatch.setenv("CLAUDIA_ADMIN_PASSWORD_FILE", str(secret))
    result = plan("--no-tls", tmp_path=tmp_path / "b")
    assert "administrators: ben (named at start with --admin)" in result.banner


@pytest.mark.parametrize(
    ("args", "said"),
    [
        (["--admin", "anna"], "--admin-password-file"),
        (["--admin-password-file", "x"], "--admin NAME"),
        (["--admin", "anna", "--admin-password-file", "/nonexistent/password"], "cannot read"),
    ],
)
def test_admin_options_that_cannot_work_stop_the_start(tmp_path, args, said):
    with pytest.raises(UsageError, match=said):
        plan("--no-tls", *args, tmp_path=tmp_path)


def test_max_documents_given_on_the_command_line_overrides_what_was_saved_but_does_not_replace_it(tmp_path):
    from claudia_server.server_settings import ServerSettings, save_settings

    save_settings(tmp_path, ServerSettings(max_documents=7))

    overridden = plan("--no-tls", "--max-documents", "3", tmp_path=tmp_path)
    assert overridden.app.state.hub.max_documents == 3

    not_overridden = plan("--no-tls", tmp_path=tmp_path)
    assert not_overridden.app.state.hub.max_documents == 7  # the override of the earlier run was never saved


def test_max_documents_without_any_saved_settings_falls_back_to_the_built_in_default(tmp_path):
    from claudia_server.hub import DEFAULT_MAX_DOCUMENTS

    result = plan("--no-tls", tmp_path=tmp_path)
    assert result.app.state.hub.max_documents == DEFAULT_MAX_DOCUMENTS


def test_an_access_secret_saved_through_the_settings_applies_without_any_option(tmp_path):
    from claudia_server.server_settings import ServerSettings, save_settings

    save_settings(tmp_path, ServerSettings(max_documents=5, access_secret=SECRET))
    app = plan("--no-tls", tmp_path=tmp_path).app
    assert listing(app) == 401
    assert listing(app, Authorization=f"Bearer {SECRET}") == 200


def test_an_operator_access_secret_overrides_the_saved_one_without_replacing_it(tmp_path):
    from claudia_server.server_settings import ServerSettings, load_settings, save_settings

    save_settings(tmp_path, ServerSettings(max_documents=5, access_secret=SECRET))
    other = "a-completely-different-secret-99"
    app = plan("--no-tls", "--access-secret-file", _write(tmp_path / "other-secret", other), tmp_path=tmp_path).app
    assert listing(app, Authorization=f"Bearer {other}") == 200
    assert listing(app, Authorization=f"Bearer {SECRET}") == 401
    assert load_settings(tmp_path, default_max_documents=1).access_secret == SECRET  # untouched on disk


def _write(path, text):
    path.write_text(text)
    return str(path)


# -- containers (D395) ----------------------------------------------------------------------------------
def test_the_server_offers_the_three_built_in_container_types_and_says_so_at_start_up(tmp_path):
    prepared = plan(tmp_path=tmp_path)
    assert any(line.startswith("containers: latex, mermaid, typst") for line in prepared.banner)


def test_a_manifest_in_the_plugins_folder_is_offered_and_a_bad_one_is_named_in_the_banner(tmp_path):
    import json

    folder = tmp_path / "plugins"
    folder.mkdir()
    (folder / "pikchr.json").write_text(
        json.dumps(
            {
                "api": 1,
                "type": "pikchr",
                "version": "1.0",
                "title": "Pikchr",
                "requires": [{"tool": "pikchr"}],
                "cli": {"argv": ["${tool.pikchr}", "${input}"], "output": "stdout"},
            }
        )
    )
    (folder / "broken.json").write_text("{nope")
    prepared = plan(tmp_path=tmp_path)
    banner = "\n".join(prepared.banner)
    assert "pikchr" in banner and "not used, plugins/broken.json" in banner


# ------------------------------------------------------------------------ one server, app modules (D430, D433-D435)
def test_a_server_serves_every_app_by_default_and_fewer_when_asked(tmp_path):
    from starlette.testclient import TestClient

    assert plan("--no-tls", tmp_path=tmp_path).app.state.suite.apps == ("computes", "composes", "creates")
    fewer = plan("--no-tls", "--apps", "creates, composes", tmp_path=tmp_path)
    assert fewer.app.state.suite.apps == ("creates", "composes")
    assert any(line.startswith("serving creates, composes on ws://") for line in fewer.banner)
    assert TestClient(fewer.app).get("/api/docs").json()["apps"] == ["creates", "composes"]


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["--apps", "computes,spreadsheets"], "choose from"),
        (["--apps", ","], "choose from"),
        (["--apps", "composes,composes"], "each app once"),
        (["--exit-when-idle", "0"], "positive"),
    ],
)
def test_impossible_app_choices_are_refused(tmp_path, args, message):
    with pytest.raises(UsageError, match=message):
        plan("--no-tls", *args, tmp_path=tmp_path)


def test_apps_and_model_cannot_both_be_given(tmp_path, capsys):
    with pytest.raises(SystemExit):
        plan("--apps", "computes", "--model", "claudia_composes:TextModel", tmp_path=tmp_path)
    assert "not allowed with" in capsys.readouterr().err


def test_a_second_server_on_the_same_folder_is_refused_until_the_first_has_stopped(tmp_path):
    folder = str(tmp_path / "docs")
    first = plan("--no-tls", "--dir", folder, tmp_path=tmp_path)
    with pytest.raises(UsageError, match="another Claudia server uses"):
        plan("--no-tls", "--dir", folder, tmp_path=tmp_path / "s2")
    first.close()
    plan("--no-tls", "--dir", folder, tmp_path=tmp_path / "s3").close()


def test_exit_when_idle_gives_the_server_a_watch_and_says_so(tmp_path):
    result = plan("--no-tls", "--exit-when-idle", "300", tmp_path=tmp_path)
    assert result.idle is not None and result.idle.seconds == 300
    assert any("--exit-when-idle" in line for line in result.banner)
    assert plan("--no-tls", tmp_path=tmp_path / "other").idle is None


def test_one_language_model_answers_in_every_app_that_has_a_lens(tmp_path, model_folder, fake_model):
    import asyncio

    result = plan("--no-tls", "--ai-model-dir", str(model_folder), tmp_path=tmp_path)
    assert len(fake_model) == 1, "loaded once for all apps"
    suite = result.app.state.suite

    async def engines():
        found = {}
        for module in suite:
            hosted = await module.hub.open("x", create=True)
            found[module.app] = type(hosted.ai.engine).__name__
        return found

    # every app's ai asks the one desk who answers (E7.11); the model behind it was loaded once, above
    assert asyncio.run(engines()) == {"computes": "AiRouter", "composes": "AiRouter", "creates": "AiRouter"}
    result.close()


def test_a_file_the_server_cannot_read_is_not_reported_as_a_redirect_problem(monkeypatch, capsys):
    """An OSError while the server is made (a folder it may not read) must name itself, not the redirect port."""
    from claudia_server import cli

    def refuse(argv=None):
        raise PermissionError(13, "Permission denied", "/app/hyphenation/hyph-de-1996.pat.txt")

    monkeypatch.setattr(cli, "make_plan", refuse)
    assert cli.main([]) == 2
    error = capsys.readouterr().err
    assert "Permission denied" in error and "hyph-de-1996.pat.txt" in error
    assert "redirect" not in error


def test_a_redirect_port_that_cannot_be_opened_is_reported_as_such(monkeypatch, capsys):
    from types import SimpleNamespace

    from claudia_server import cli

    plan = SimpleNamespace(redirect_from=80, uvicorn_options={"host": "0.0.0.0", "port": 8765})
    monkeypatch.setattr(cli, "make_plan", lambda argv=None: plan)

    def refuse(host, port, _to_port):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(cli.redirect, "start", refuse)
    assert cli.main([]) == 2
    assert "cannot listen for the redirect" in capsys.readouterr().err


def test_the_latex_programs_of_the_settings_are_used_as_they_are_when_a_container_is_drawn(tmp_path):
    """CODE-55: an administrator who changes a program in Server settings is not asked to restart the server."""
    from claudia_server.cli import _renderings
    from claudia_server.fonts import FontService
    from claudia_server.server_settings import ServerSettings, TypesetSettings

    settings = ServerSettings(max_documents=10)
    fonts = FontService.from_folders([], tmp_path / "webfonts", shipped=[], added_root=tmp_path / "fonts")
    desk, _ = _renderings(settings, tmp_path, fonts)

    def configured() -> dict[str, str | None]:
        return {entry.name: entry.path for entry in desk.service.tools.configured()}

    assert configured() == {}
    settings.typeset = TypesetSettings(xelatex="/opt/tex/xelatex", pdftocairo="/opt/poppler/pdftocairo")
    assert configured() == {"xelatex": "/opt/tex/xelatex", "pdftocairo": "/opt/poppler/pdftocairo"}
    settings.typeset = TypesetSettings(xelatex="/other/xelatex")
    assert configured() == {"xelatex": "/other/xelatex"}


def test_sealed_documents_get_a_hashing_cost_that_is_measured_once_the_server_runs(tmp_path):
    from unittest.mock import Mock

    sealed = plan("--dir", str(tmp_path / "docs"), tmp_path=tmp_path)
    assert sealed.kdf is not None and sealed.kdf.describe()["measured"] is False, "planning does not measure"
    assert sealed.kdf.describe()["target_seconds"] == 0.75
    assert any("password hashing" in line for line in sealed.banner)
    sealed.kdf.start = Mock()
    sealed.start()
    sealed.kdf.start.assert_called_once_with()


def test_documents_that_are_not_sealed_have_no_hashing_cost_to_measure(tmp_path):
    memory = plan(tmp_path=tmp_path)
    assert memory.kdf is None
    memory.start()  # nothing to start, and no error


# ---------------------------------------------------------------- Claude as the AI provider (E7.11)
KEY = "sk-ant-test-a7Q2"


@pytest.fixture
def anthropic():
    from claudia_ai.testing import FakeAnthropic

    with FakeAnthropic(key=KEY, answer=lambda messages: "Claude heard: " + messages[-1]["content"]) as fake:
        yield fake


def save_claude(tmp_path, *, key=KEY, confirmed=True):
    from claudia_server.server_settings import AiSettings, Changed, ClaudeSettings, ServerSettings, save_settings

    claude = ClaudeSettings("claude-sonnet-5-5", key, Changed("anna", "2026-11-22T10:00:00Z") if confirmed else None)
    save_settings(tmp_path, ServerSettings(max_documents=5, ai=AiSettings(provider="claude", claude=claude)))


def test_the_operators_key_comes_from_a_file_or_the_environment_and_the_file_wins(tmp_path, monkeypatch):
    from claudia_server.cli import _operator_anthropic_key, build_parser

    keyfile = tmp_path / "key"
    keyfile.write_text(" sk-ant-from-file \n")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-from-env")
    assert (
        _operator_anthropic_key(build_parser().parse_args(["--anthropic-key-file", str(keyfile)])) == "sk-ant-from-file"
    )
    assert _operator_anthropic_key(build_parser().parse_args([])) == "sk-ant-from-env"
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    assert _operator_anthropic_key(build_parser().parse_args([])) is None


def test_a_key_that_is_asked_for_but_empty_or_unreadable_stops_the_server(tmp_path, monkeypatch):
    empty = tmp_path / "empty"
    empty.write_text("\n")
    with pytest.raises(UsageError, match="--anthropic-key-file: cannot read"):
        plan("--no-tls", "--anthropic-key-file", str(tmp_path / "missing"), tmp_path=tmp_path)
    with pytest.raises(UsageError, match="key is empty"):
        plan("--no-tls", "--anthropic-key-file", str(empty), tmp_path=tmp_path)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    with pytest.raises(UsageError, match="key is empty"):
        plan("--no-tls", tmp_path=tmp_path)


def asked_in_a_document_whose_owner_allowed_claude(result):
    from starlette.testclient import TestClient
    from test_server_app import Peer

    with TestClient(result.app) as client:
        peer = Peer(client, user="Annabelle", password="Correct-Horse-9", create=True)
        try:
            assert peer.request("set_ai_consent", {"allowed": True})["ok"]
            assert peer.request("chat", {"text": "@ai hello"})["ok"]
            while not any(f.get("event") == "chat" and f["data"]["author"] == "ai" for f in peer.pushed):
                peer.pushed.append(peer.socket.receive_json())
            reply = next(f["data"] for f in peer.pushed if f.get("event") == "chat" and f["data"]["author"] == "ai")
        finally:
            peer.close()
    return reply


def test_claude_chosen_on_the_settings_page_still_answers_after_a_restart(tmp_path, anthropic):
    save_claude(tmp_path)
    result = plan("--no-tls", "--dir", str(tmp_path / "docs"), "--anthropic-base-url", anthropic.url, tmp_path=tmp_path)
    assert any("Claude" in line and "where the document owners allow" in line for line in result.banner)
    reply = asked_in_a_document_whose_owner_allowed_claude(result)
    assert reply["text"].endswith("Claude heard: hello") and reply["via"]["provider"] == "claude"
    result.close()


def test_the_operators_key_wins_over_the_saved_one(tmp_path, anthropic):
    save_claude(tmp_path, key="sk-ant-saved-and-wrong")
    keyfile = tmp_path / "key"
    keyfile.write_text(KEY)
    result = plan(
        "--no-tls",
        "--dir",
        str(tmp_path / "docs"),
        "--anthropic-base-url",
        anthropic.url,
        "--anthropic-key-file",
        str(keyfile),
        tmp_path=tmp_path,
    )
    reply = asked_in_a_document_whose_owner_allowed_claude(result)
    assert reply["via"]["provider"] == "claude" and anthropic.requests[-1].key == KEY
    result.close()


def test_claude_without_the_administrators_confirmed_sentence_is_not_asked(tmp_path, anthropic):
    save_claude(tmp_path, confirmed=False)
    result = plan("--no-tls", "--dir", str(tmp_path / "docs"), "--anthropic-base-url", anthropic.url, tmp_path=tmp_path)
    reply = asked_in_a_document_whose_owner_allowed_claude(result)
    assert reply["via"]["provider"] == "stand-in" and anthropic.requests == []
    result.close()
