import math

import pytest

from metrics import auc, balanced_accuracy, fact_in_text, reciprocal_rank, wilson_interval


def test_fact_matching_ignores_case_and_spacing():
    assert fact_in_text("12 ngày", "Nhân viên được nghỉ 12   NGÀY mỗi năm.")
    assert not fact_in_text("13 ngày", "Nhân viên được nghỉ 12 ngày mỗi năm.")


def test_reciprocal_rank():
    assert reciprocal_rank([False, False, True]) == pytest.approx(1 / 3)
    assert reciprocal_rank([True, True]) == 1.0
    assert reciprocal_rank([False, False]) == 0.0
    assert reciprocal_rank([]) == 0.0


def test_wilson_interval_known_values():
    low, high = wilson_interval(8, 10)
    assert low == pytest.approx(0.490, abs=0.005)
    assert high == pytest.approx(0.943, abs=0.005)


def test_wilson_interval_edges_stay_inside_0_1():
    low, high = wilson_interval(10, 10)
    assert high == 1.0 and 0.67 < low < 0.75
    assert wilson_interval(0, 10)[0] == 0.0
    assert wilson_interval(0, 0) == (0.0, 0.0)


def test_wilson_interval_narrows_with_more_data():
    small = wilson_interval(8, 10)
    large = wilson_interval(80, 100)
    assert (large[1] - large[0]) < (small[1] - small[0])


def test_balanced_accuracy():
    assert balanced_accuracy(9, 10, 5, 10) == pytest.approx(0.7)
    assert balanced_accuracy(0, 0, 3, 4) == pytest.approx(0.375)


def test_auc_perfect_random_and_ties():
    assert auc([0.9, 0.8], [0.1, 0.2]) == 1.0
    assert auc([0.1], [0.9]) == 0.0
    assert auc([0.5, 0.5], [0.5, 0.5]) == 0.5
    assert math.isnan(auc([], [0.1]))
