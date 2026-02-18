import pytest

from app.services.splits import SplitError, calculate_equal_split


class TestEqualSplit:
    def test_split_evenly_divisible(self):
        splits = calculate_equal_split(1000, [1, 2])
        assert splits == {1: 500, 2: 500}
        assert sum(splits.values()) == 1000

    def test_split_with_remainder(self):
        splits = calculate_equal_split(1000, [1, 2, 3])
        assert sum(splits.values()) == 1000
        assert set(splits.values()) == {333, 334}
        assert splits[1] == 334

    def test_split_one_cent_among_three(self):
        splits = calculate_equal_split(1, [1, 2, 3])
        assert splits == {1: 1, 2: 0, 3: 0}
        assert sum(splits.values()) == 1

    def test_split_single_person(self):
        splits = calculate_equal_split(1000, [1])
        assert splits == {1: 1000}

    def test_split_zero_amount_raises(self):
        with pytest.raises(SplitError, match="Amount must be positive"):
            calculate_equal_split(0, [1, 2])

    def test_split_negative_amount_raises(self):
        with pytest.raises(SplitError, match="Amount must be positive"):
            calculate_equal_split(-100, [1, 2])

    def test_split_empty_members_raises(self):
        with pytest.raises(SplitError, match="At least one member required"):
            calculate_equal_split(1000, [])

    def test_split_always_sums_to_total(self):
        for amount in [1, 7, 100, 999, 10000, 99999]:
            for num_members in range(1, 6):
                members = list(range(1, num_members + 1))
                splits = calculate_equal_split(amount, members)
                assert sum(splits.values()) == amount
