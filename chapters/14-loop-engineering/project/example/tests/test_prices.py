from shop.prices import best_sellers, discount, split_bill, with_vat


def test_a_bill_that_fits():
    assert split_bill(100, 4) == [25, 25, 25, 25]


def test_a_bill_that_does_not_fit():
    assert split_bill(100, 3) == [34, 33, 33]


def test_vat():
    assert with_vat(10_000, 0.19) == 11_900


def test_no_discount_for_one_piece():
    assert discount(1, member=False) == 0.0


def test_discount_from_ten_pieces_on():
    assert discount(10, member=False) == 0.10
    assert discount(10, member=True) == 0.10


def test_discount_for_members():
    assert discount(1, member=True) == 0.05


def test_the_best_comes_first():
    assert best_sellers({"City": 5, "Kids": 9}, 1) == ["Kids"]


def test_equal_ones_by_the_alphabet():
    assert best_sellers({"City": 5, "Cargo": 5, "Kids": 9}, 2) == ["Kids", "Cargo"]
