"""SEC-42: a picture a container makes shows what its document says (a formula, a diagram). A server that seals its
documents keeps none of those pictures on disk, where they would lie unencrypted beside the sealed files; a server of
plain documents keeps them, as before, so that the same text is not drawn twice.
"""

import pytest

from claudia_composes import TextModel
from claudia_server.cli import make_plan
from claudia_server.document_plan import PLAIN, SEALED, DocumentPlan, RenderPlan, Shared, model_spec


def hub_of(plan):
    return plan.app.state.suite.first.hub


@pytest.mark.parametrize(("store", "keeps"), [("--dir", False), ("--plain-dir", True)])
def test_the_server_keeps_the_pictures_of_containers_only_where_its_documents_are_plain(tmp_path, store, keeps):
    plan = make_plan([store, str(tmp_path / "docs"), "--state-dir", str(tmp_path / "state")])
    assert hub_of(plan).renderings.service.keeps_results is keeps


def test_a_sealed_server_lets_go_of_the_pictures_an_earlier_version_kept(tmp_path):
    state = tmp_path / "state"
    left = [state / "render" / "results" / "a.svg", state / "render" / "plugins" / "latex" / "results" / "b.svg"]
    for path in left:
        path.parent.mkdir(parents=True)
        path.write_text("<svg>the formula of a sealed document</svg>")
    make_plan(["--dir", str(tmp_path / "docs"), "--state-dir", str(state)])
    assert [path.exists() for path in left] == [False, False]


@pytest.mark.parametrize(("store", "keeps"), [(SEALED, False), (PLAIN, True)])
def test_a_document_process_keeps_the_pictures_only_of_a_plain_document(tmp_path, store, keeps):
    render = RenderPlan(tmp_path / "state", tmp_path / "plugins")
    plan = DocumentPlan("composes", model_spec(TextModel), store, tmp_path / "docs", render=render)
    assert plan.renderings(Shared()).service.keeps_results is keeps
