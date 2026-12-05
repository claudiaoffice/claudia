"""How the heavy jobs of a server's documents run is a setting (E3.15 S5, #709, D1882; round 1 Q3 and Q7): kept in the
server's settings file, given on the command line, changed by an administrator, and sent to every document process."""

import pytest
from test_supervisor import admin_session, watched

from claudia_server.server_settings import DEFAULT_JOB_LIMITS, JobSettings, ServerSettings


def test_the_settings_of_heavy_jobs_are_kept_with_the_servers_settings():
    settings = ServerSettings(max_documents=10)
    assert settings.jobs == JobSettings()
    settings.jobs = JobSettings(
        heavy_jobs=3, wait_seconds=0.5, idle_seconds=30, limits={**DEFAULT_JOB_LIMITS, "formula": 5}
    )
    assert ServerSettings.load(settings.dump()).jobs == settings.jobs
    assert ServerSettings.load({"max_documents": 3}).jobs == JobSettings()  # saved before it existed


def test_the_command_line_says_how_many_heavy_jobs_run_at_once(tmp_path):
    from claudia_server.cli import UsageError

    with pytest.raises(UsageError):
        watched(tmp_path / "a", "--heavy-jobs", "0")
    with watched(tmp_path / "b", "--heavy-jobs", "3") as client:
        processes = client.app.state.suite.module("composes").processes
        assert processes.tokens.count == 3 and processes.jobs.heavy_jobs == 3


def test_an_administrator_changes_how_heavy_jobs_run_and_every_document_process_hears_of_it(tmp_path):
    with watched(tmp_path) as client:
        admin_session(client, tmp_path)
        answer = client.put("/api/admin/settings/jobs", json={"heavy_jobs": 5, "limits": {"export": 300}})
        assert answer.status_code == 200, answer.text
        jobs = answer.json()["jobs"]
        assert jobs["heavy_jobs"] == 5 and jobs["limits"] == {**DEFAULT_JOB_LIMITS, "export": 300}
        module = client.app.state.suite.module("computes")
        assert module.processes.tokens.count == 5
        assert module.shared().jobs.limits["export"] == 300  # what every document process is sent
        assert client.put("/api/admin/settings/jobs", json={"heavy_jobs": 0}).status_code == 400
        assert client.put("/api/admin/settings/jobs", json={"limits": {"pack": 3}}).status_code == 400
        assert client.put("/api/admin/settings/jobs", json={"later": 1}).status_code == 400
        assert client.get("/api/admin/settings").json()["jobs"]["heavy_jobs"] == 5
