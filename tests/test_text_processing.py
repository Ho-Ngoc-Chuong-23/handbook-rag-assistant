from text_processing import TextAnalyzer, fold_accents, normalize


def test_normalize_lowercases_and_collapses_spaces():
    assert normalize("  Nghỉ   PHÉP \n năm ") == "nghỉ phép năm"


def test_normalize_unifies_unicode_forms():
    decomposed = "nghã"          # 'a' + combining tilde
    assert normalize(decomposed) == normalize("nghã")


def test_fold_accents_handles_d_with_stroke():
    assert fold_accents("Đà Nẵng, nghỉ phép năm") == "Da Nang, nghi phep nam"


def test_numbers_and_emails_stay_in_one_piece():
    words = TextAnalyzer().words("Phụ cấp 300.000 đồng, gửi security@songhuong.example, tăng 80%")
    assert "300.000" in words
    assert "security@songhuong.example" in words
    assert "80%" in words


def test_stopwords_and_question_words_are_removed():
    words = TextAnalyzer().words("Một năm được nghỉ phép bao nhiêu ngày?")
    assert words == ["năm", "nghỉ", "phép", "ngày"]


def test_word_pairs_are_added():
    terms = TextAnalyzer(use_bigrams=True).terms("nghỉ phép năm")
    assert "nghỉ_phép" in terms and "phép_năm" in terms and "nghỉ" in terms


def test_no_pairs_when_switched_off():
    assert TextAnalyzer(use_bigrams=False).terms("nghỉ phép năm") == ["nghỉ", "phép", "năm"]


def test_folding_removes_accents_from_terms_and_stopwords():
    analyzer = TextAnalyzer(fold_accents=True, use_bigrams=False)
    # 'được' is a stopword; folded it must still be recognised as one
    assert analyzer.words("được nghỉ phép") == ["nghi", "phep"]


def test_empty_text():
    assert TextAnalyzer().terms("") == []
