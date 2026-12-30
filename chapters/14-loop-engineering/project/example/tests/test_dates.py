from shop.dates import free_days, minutes


def test_a_day_shift():
    assert minutes("08:00", "16:30") == 510


def test_a_night_shift():
    assert minutes("22:30", "06:15") == 465


def test_the_last_day_counts():
    assert free_days([2, 3], 5) == [1, 4, 5]
