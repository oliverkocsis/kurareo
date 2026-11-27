import pytest

from src.checker import Status, acceptable_answers, check_answer


def status(typed, expected, lang="nl", strictness="normal"):
    return check_answer(typed, expected, lang, strictness).status


@pytest.mark.parametrize("typed", ["omdat", "Omdat", "  OMDAT  ", "omdat."])
def test_case_whitespace_and_punctuation_are_ignored(typed):
    assert status(typed, "omdat") == Status.CORRECT


def test_diacritics_are_optional():
    result = check_answer("de carriere", "de carrière", "nl")
    assert result.status == Status.CORRECT
    assert "Accents" in result.note
    assert status("geinteresseerd", "geïnteresseerd") == Status.CORRECT


def test_strict_mode_wants_accents_and_no_typos():
    assert status("geinteresseerd", "geïnteresseerd", strictness="strict") == Status.ALMOST
    assert status("omdatt", "omdat", strictness="strict") == Status.WRONG


def test_small_typo_is_almost_correct():
    result = check_answer("vergaderng", "de vergadering", "nl")
    assert result.status == Status.ALMOST  # missing article and a typo
    assert "article" in result.note
    assert status("vergadring", "de vergadering", strictness="strict") == Status.WRONG
    assert status("de vergaderng", "de vergadering") == Status.ALMOST
    assert status("de vergaderng", "de vergadering", strictness="lenient") == Status.ALMOST


def test_short_words_get_no_typo_tolerance():
    assert status("dit", "dat") == Status.WRONG
    assert status("xyz", "of") == Status.WRONG


def test_missing_and_wrong_article():
    missing = check_answer("vergadering", "de vergadering", "nl")
    assert missing.status == Status.ALMOST and "article" in missing.note
    wrong = check_answer("het vergadering", "de vergadering", "nl")
    assert wrong.status == Status.ALMOST and "de, not het" in wrong.note


def test_alternatives_and_hints_in_english():
    assert acceptable_answers("still / anyway (despite that)")[:2] == ["still", "anyway"]
    assert status("anyway", "still / anyway (despite that)", "en") == Status.CORRECT
    assert status("next", "subsequently / next (in a sequence)", "en") == Status.CORRECT
    assert status("that", "that (conjunction)", "en") == Status.CORRECT


def test_english_to_and_articles_are_optional():
    assert status("wait for", "to wait for", "en") == Status.CORRECT
    assert status("to stop", "to quit / to stop (doing)", "en") == Status.CORRECT
    assert status("the meeting", "meeting", "en") == Status.CORRECT


def test_optional_words_in_dutch():
    expected = "Daar ben ik het (niet) mee eens."
    assert status("Daar ben ik het mee eens", expected) == Status.CORRECT
    assert status("daar ben ik het niet mee eens", expected) == Status.CORRECT


def test_slash_without_spaces_is_literal():
    assert status("Geachte heer/mevrouw", "Geachte heer/mevrouw,") == Status.CORRECT


def test_phrases_tolerate_a_few_typos_but_not_wrong_words():
    expected = "Ik blijf thuis, omdat ik ziek ben."
    assert status("ik blijf thuis omdat ik ziek ben", expected) == Status.CORRECT
    assert status("ik blijf thuis omdat ik zeik ben", expected) == Status.ALMOST
    assert status("ik ga naar huis want ik ben moe", expected) == Status.WRONG


def test_empty_answer_is_wrong():
    assert status("", "omdat") == Status.WRONG


def test_diff_marks_missing_and_extra_characters():
    result = check_answer("omdatt", "omdat", "nl")
    assert ("extra", "t") in result.diff
    result = check_answer("omat", "omdat", "nl")
    assert ("missing", "d") in result.diff
    assert "".join(t for op, t in result.diff if op != "extra") == "omdat"


def test_sentence_ignores_case_punctuation_spacing_and_dashes():
    from src.checker import check_sentence
    expected = "Ik blijf thuis, omdat ik ziek ben."
    for typed in ("ik blijf thuis omdat ik ziek ben", "IK BLIJF THUIS, OMDAT IK ZIEK BEN!!",
                  "  Ik   blijf thuis ,omdat ik ziek ben . "):
        assert check_sentence(typed, expected).status == Status.CORRECT
    assert check_sentence("Zonne-energie is schoon.", "Zonne energie is schoon").status == Status.CORRECT
    assert check_sentence("Hij zegt “ja” – echt.", 'Hij zegt "ja", echt.').status == Status.CORRECT
    assert check_sentence("Hij pakt z’n jas.", "Hij pakt z'n jas.").status == Status.CORRECT


def test_sentence_accents_optional_and_typos_almost():
    from src.checker import check_sentence
    assert check_sentence("Ze maakt snel carriere.", "Ze maakt snel carrière.").status == Status.CORRECT
    almost = check_sentence("Ik blijf thuis, omdat ik zeik ben.", "Ik blijf thuis, omdat ik ziek ben.")
    assert almost.status == Status.ALMOST


def test_sentence_missing_words_or_wrong_order_are_wrong():
    from src.checker import check_sentence
    assert check_sentence("Ik blijf thuis.", "Ik blijf thuis, omdat ik ziek ben.").status == Status.WRONG
    assert check_sentence("Ik ben ziek omdat thuis blijf ik.", "Ik blijf thuis, omdat ik ziek ben.").status == Status.WRONG
    assert check_sentence("", "Ik blijf thuis.").status == Status.WRONG


def test_sentence_article_is_not_special():
    from src.checker import check_sentence
    assert check_sentence("Hond blaft.", "De hond blaft.").status == Status.WRONG
