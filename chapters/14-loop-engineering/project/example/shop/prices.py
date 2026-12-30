"""Prices and bills. Some of this is wrong, and the tests know it."""


def split_bill(cents, people):
    """Equal parts in whole cents. If it doesn't fit, the first ones pay one more."""
    return [cents // people] * people


def with_vat(net, rate):
    """The price with tax, in cents, rounded."""
    return round(net + rate)


def discount(pieces, member):
    """10% from 10 pieces on, 5% for members, and the better one of the two."""
    if pieces >= 10:
        return 0.10
    return 0.0


def best_sellers(sold, count):
    """The names with the most pieces. If two are equal, go by the alphabet."""
    return sorted(sold, key=sold.get)[:count]
