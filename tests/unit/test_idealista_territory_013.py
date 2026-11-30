"""Aliases novos têm contexto obrigatório e não alteram a resolução do legado."""

import pandas as pd
import pytest

from pipelines.collectors.idealista.snapshot import IdealistaError
from pipelines.collectors.idealista.territory import TerritoryResolver


def resolver():
    return TerritoryResolver(pd.DataFrame({"dico": ["3101", "4501", "4401"],
                                          "official_name": ["Calheta", "Calheta de São Jorge", "Santa Cruz da Graciosa"]}),
                             pd.DataFrame({"dicofre": ["440102"], "dico": ["4401"], "official_name": ["Luz"]}),
                             parish_synonyms=[])


def test_islands_and_mislabelled_parish_are_only_resolved_with_explicit_context():
    actual = resolver().resolve_metadata({"Município": "Calheta (São Jorge)",
                                          "Sub-região": "São Jorge (Ilha dos Açores)"})
    assert actual["dico"] == "4501"
    luz = resolver().resolve_metadata({"Município": "Luz", "Sub-região": "Santa Cruz da Graciosa"})
    assert (luz["dico"], luz["dicofre"]) == ("4401", "440102")
    with pytest.raises(IdealistaError):
        resolver().resolve_metadata({"Município": "Luz", "Sub-região": "Faro"})


def test_new_alias_does_not_reinterpret_historic_file_name():
    with pytest.raises(IdealistaError):
        resolver().resolve_file("Calheta (São Jorge).json")
