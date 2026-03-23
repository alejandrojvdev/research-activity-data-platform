from __future__ import annotations

from etl.load_core.loader import _split_people


def test_split_people_keeps_comma_separated_full_names_as_multiple_authors():
    raw = "Francisco Utray, Belén Ruiz-Mezcua, Israel González Carrasco"

    result = _split_people(raw)

    assert result == [
        "FRANCISCO UTRAY",
        "BELÉN RUIZ MEZCUA",
        "ISRAEL GONZÁLEZ CARRASCO",
    ]


def test_split_people_reorders_inverted_names_when_semicolon_separates_people():
    raw = "LOPEZ CUADRADO, JOSE LUIS; GONZALEZ CARRASCO, ISRAEL"

    result = _split_people(raw)

    assert result == [
        "JOSE LUIS LOPEZ CUADRADO",
        "ISRAEL GONZALEZ CARRASCO",
    ]


def test_split_people_supports_multiple_inverted_names_in_one_chunk():
    raw = "LOPEZ CUADRADO, JOSE LUIS, GONZALEZ CARRASCO, ISRAEL"

    result = _split_people(raw)

    assert result == [
        "JOSE LUIS LOPEZ CUADRADO",
        "ISRAEL GONZALEZ CARRASCO",
    ]
