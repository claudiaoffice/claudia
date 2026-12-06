"""No language data that forbids commercial use is shipped (E17.9, D1846, ``specs/server/language-packages.feature``):
every source the packaged ``languages.lock.json`` builds a package from has a credit, and none is refused by
``claudia_language._licences`` (a licence that forbids commercial use, or DeReWo, SUBTLEX-DE, the Leipzig Wortschatz
and their like)."""

from __future__ import annotations

from claudia_language import _licences
from claudia_language.build import read_lock


def test_no_source_of_a_language_package_forbids_commercial_use():
    lock = read_lock()
    used = {source.id: source for tag in lock.packages for source in lock.sources_of(tag) if source.credit}
    assert used, "the lock builds no package from a credited source"
    refused = {source_id: _licences.refusal(source.credit) for source_id, source in used.items()}
    assert not {k: v for k, v in refused.items() if v}, refused


def test_every_part_of_a_package_names_its_source_and_licence():
    lock = read_lock()
    for tag, spec in lock.packages.items():
        parts = [d["source"] for d in spec["dictionaries"].values()] + [spec["frequencies"]]
        parts += [spec["thesaurus"]["source"]] if "thesaurus" in spec else []
        for source_id in parts:
            credit = lock.sources[source_id].credit
            assert credit and credit["licence"] and credit["home"], f"{tag}: {source_id} has no licence to show"
