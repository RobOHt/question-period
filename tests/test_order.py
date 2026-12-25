import itertools

import pytest

from qp.order import ORDERS, expected_at_random, reached, share_within


def test_a_question_counts_from_the_first_item_that_raises_it():
    assert reached([5, 3, 9, 1], [[1, 9], [5], [], [7]]) == [3, 1, None, None]


def test_share_within():
    places = [3, 1, None, 20]
    assert share_within(places, 1) == 0.25
    assert share_within(places, 3) == 0.5
    assert share_within(places, 100) == 0.75
    assert share_within([], 10) == 0.0


@pytest.mark.parametrize(("count", "matching", "k"), [(6, 1, 2), (6, 2, 3), (5, 5, 1), (7, 3, 7), (4, 0, 2)])
def test_chance_against_counting_every_order(count, matching, k):
    good = sum(min(p[:matching], default=count) < k for p in itertools.permutations(range(count)))
    total = len(list(itertools.permutations(range(count))))
    assert expected_at_random(count, matching, k) == pytest.approx(good / total)


def test_orders():
    a = {"place": 1, "severity": 20, "bucket": 4, "dollars": 90_000, "chance": 10}
    b = {"place": 2, "severity": 80, "bucket": 1, "dollars": 500, "chance": 60}
    first = {name: min((a, b), key=key) is a for name, key in ORDERS.items()}
    assert first == {
        "written": True,
        "severity": False,
        "payer": False,
        "passes": False,  # cleanup goes last, whatever it would cost
        "dollars": True,
        "asked": False,
    }


def test_within_a_bucket_the_larger_sum_comes_first():
    small, large = ({"bucket": 2, "dollars": d} for d in (100, 9000))
    assert ORDERS["payer"](large) < ORDERS["payer"](small)
