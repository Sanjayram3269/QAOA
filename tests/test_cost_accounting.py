"""Tests for the amortized resource-accounting conservation identity."""


def _allocated(s0: int, s1: int, s2: int) -> tuple[int, int, int, int]:
    n0 = s0 // 3
    n1 = s0 // 3 + s1
    n2 = s0 // 3 + s2
    total = s0 + s1 + s2
    return n0, n1, n2, total


def test_cost_worked_example() -> None:
    s0, s1, s2 = 30720, 384, 384
    n0, n1, n2, total = _allocated(s0, s1, s2)
    assert n0 == 10240
    assert n1 == 10624
    assert n2 == 10624
    assert n0 + n1 + n2 == 31488
    assert total == 31488
    assert n0 + n1 + n2 == total
    # actual total reconciliation
    assert s0 + s1 + s2 == 31488


def test_cost_conservation_identity_general() -> None:
    for s0 in (300, 30720, 80 * 256, 80 * 512):
        for s1 in (256, 384, 512):
            for s2 in (256, 384, 512):
                n0, n1, n2, total = _allocated(s0 - (s0 % 3), s1, s2)
                # conservation holds for any divisible S0
                assert n0 + n1 + n2 == (s0 - (s0 % 3)) + s1 + s2
                assert n0 == (s0 - (s0 % 3)) // 3
                assert n1 == (s0 - (s0 % 3)) // 3 + s1
                assert n2 == (s0 - (s0 % 3)) // 3 + s2


def test_marginal_less_than_total() -> None:
    s0, s1, s2 = 30720, 384, 384
    marginal = s1 + s2
    total = s0 + s1 + s2
    assert marginal < total
    assert marginal == 768