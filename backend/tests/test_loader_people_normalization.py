from __future__ import annotations

from etl.load_core.loader import (
    _canonical_person_name,
    _duplicate_candidate_reason,
    _requires_manual_identity_review,
    _split_people,
)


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


def test_split_people_treats_ampersand_as_author_separator():
    raw = "Belén Ruiz-Mezcua & Israel González Carrasco"

    result = _split_people(raw)

    assert result == [
        "BELÉN RUIZ MEZCUA",
        "ISRAEL GONZÁLEZ CARRASCO",
    ]


def test_split_people_treats_y_and_and_as_author_separators():
    raw = "Belén Ruiz-Mezcua y Israel González Carrasco and Francisco Utray"

    result = _split_people(raw)

    assert result == [
        "BELÉN RUIZ MEZCUA",
        "ISRAEL GONZÁLEZ CARRASCO",
        "FRANCISCO UTRAY",
    ]


def test_canonical_person_name_expands_maria_abbreviation_and_removes_single_letter_noise():
    raw = "Mª Belén R. Ruiz-Mezcua"

    result = _canonical_person_name(raw)

    assert result == "MARIA BELÉN RUIZ MEZCUA"


def test_duplicate_candidate_reason_detects_variants_with_same_surnames():
    result = _duplicate_candidate_reason("BELEN RUIZ MEZCUA", "MARIA BELEN RUIZ MEZCUA")

    assert result is not None
    score, reason = result
    assert score >= 0.9
    assert "apellidos" in reason.lower()


def test_duplicate_candidate_reason_boosts_missing_second_surname_case():
    result = _duplicate_candidate_reason("BELEN RUIZ", "BELEN RUIZ MEZCUA")

    assert result is not None
    score, reason = result
    assert score >= 0.95
    assert "segundo apellido" in reason.lower()


def test_requires_manual_identity_review_for_single_token_author():
    assert _requires_manual_identity_review("Belén") is True
    assert _requires_manual_identity_review("Belén Ruiz") is False
