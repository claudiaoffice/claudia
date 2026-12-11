"""The apps' own part of the server (CODE-29): one package each for computes, composes and creates, with its method
table (``methods``), its search, the ai's lens on its documents and its scripted stand-in, and its ``spec``, which
declares all of it (E11.13). ``registry`` makes from the specs what a document of each app gets. What every app shares
(the wire, objects, styles, names) stays in ``claudia_server`` itself. Importing one app loads neither of the others,
and reading the specs loads none."""

from __future__ import annotations

from .composes.spec import SPEC as _COMPOSES
from .computes.spec import SPEC as _COMPUTES
from .creates.spec import SPEC as _CREATES
from .spec import AiRights, AppSpec

#: The apps of the suite by name, in the order a server hosts them by default. The first is where the old address
#: makes a document when nobody says which app (D431).
APPS: dict[str, AppSpec] = {spec.name: spec for spec in (_COMPUTES, _COMPOSES, _CREATES)}


def spec_of(app: str) -> AppSpec | None:
    """The spec of the app named ``app`` (``DocumentModel.app``), or ``None`` for one the suite does not have."""
    return APPS.get(app)


__all__ = ["APPS", "AiRights", "AppSpec", "spec_of"]
