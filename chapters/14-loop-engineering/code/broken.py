"""Twelve small functions from a bike shop. Each has a bug, and checks that show it.

The last check of each function stays hidden: no loop ever sees it.
"""

TASKS = {
    "parse_price": ('''def parse_price(text):
    """A price as people write it: 12.50, or 1.450,00, or 1,450.00."""
    return float(text.replace(",", "."))''', [
        (("12.50",), 12.5), (("1.450,00",), 1450.0), (("1,450.00",), 1450.0),
        (("99",), 99.0), (("1 740,00",), 1740.0), (("2.175,50",), 2175.5)]),
    "split_bill": ('''def split_bill(cents, people):
    """Equal parts in whole cents. If it doesn't fit, the first ones pay one more."""
    return [cents // people] * people''', [
        ((100, 4), [25, 25, 25, 25]), ((100, 3), [34, 33, 33]), ((5, 3), [2, 2, 1]),
        ((7, 5), [2, 2, 1, 1, 1])]),
    "merge_days": ('''def merge_days(ranges):
    """Bookings as (first day, last day). Join those that overlap or touch."""
    result = []
    for first, last in ranges:
        if result and first <= result[-1][1]:
            result[-1] = (result[-1][0], last)
        else:
            result.append((first, last))
    return result''', [
        (([(1, 3), (2, 5)],), [(1, 5)]), (([(1, 3), (4, 6)],), [(1, 6)]),
        (([(8, 9), (1, 2)],), [(1, 2), (8, 9)]),
        (([(1, 9), (2, 3), (12, 12)],), [(1, 9), (12, 12)])]),
    "next_number": ('''def next_number(last):
    """The invoice number after this one. Keep the form: RT-0999, 2026/118, A7."""
    prefix, number = last.split("-")
    return f"{prefix}-{int(number) + 1}"''', [
        (("RT-2041",), "RT-2042"), (("RT-0007",), "RT-0008"),
        (("2026/118",), "2026/119"), (("KB-99",), "KB-100"), (("A7",), "A8"),
        (("INV-2026-009",), "INV-2026-010")]),
    "day_list": ('''def day_list(days):
    """The days of a month in short: 1-3, 5, 7-8."""
    return ", ".join(str(day) for day in days)''', [
        (([5],), "5"), (([1, 2, 3, 5, 7, 8],), "1-3, 5, 7-8"), (([],), ""),
        (([1, 2],), "1-2"), (([28, 30, 31],), "28, 30-31")]),
    "minutes": ('''def minutes(start, end):
    """The length of a shift. A night shift ends on the next day."""
    hours = int(end[:2]) - int(start[:2])
    return hours * 60 + int(end[3:]) - int(start[3:])''', [
        (("08:00", "16:30"), 510), (("22:30", "06:15"), 465), (("8:00", "9:05"), 65),
        (("23:59", "0:01"), 2)]),
    "shorten": ('''def shorten(text, limit):
    """Cut a product text at a space and add three dots, never longer than limit."""
    return text[:limit] + "..."''', [
        (("Saddle", 6), "Saddle"), (("City bike with lights", 14), "City bike..."),
        (("Cargo bike", 9), "Cargo..."), (("Kids bike in red", 16), "Kids bike in red"),
        (("one two three", 10), "one two...")]),
    "best_sellers": ('''def best_sellers(sold, count):
    """The names with the most pieces. If two are equal, go by the alphabet."""
    return sorted(sold, key=sold.get)[:count]''', [
        (({"City": 5, "Kids": 9}, 1), ["Kids"]),
        (({"City": 5, "Cargo": 5, "Kids": 9}, 2), ["Kids", "Cargo"]),
        (({"A": 1}, 3), ["A"]), (({"Z": 2, "B": 2, "M": 3}, 3), ["M", "B", "Z"])]),
    "wrap": ('''def wrap(text, width):
    """Lines for the receipt printer. Only cut a word that's longer than a line."""
    return [text[i:i + width] for i in range(0, len(text), width)]''', [
        (("a bb ccc", 4), ["a bb", "ccc"]), (("", 5), []),
        (("one two", 10), ["one two"]), (("bell saddle", 4), ["bell", "sadd", "le"]),
        (("a saddlebag", 6), ["a", "saddle", "bag"])]),
    "add_months": ('''def add_months(day, months):
    """When does a leasing contract end? 31 January plus one month is 28 February."""
    year, month, date = (int(part) for part in day.split("-"))
    return f"{year}-{month + months:02}-{date:02}"''', [
        (("2026-03-15", 2), "2026-05-15"), (("2026-11-05", 3), "2027-02-05"),
        (("2026-01-31", 1), "2026-02-28"), (("2024-01-31", 1), "2024-02-29"),
        (("2026-08-31", 18), "2028-02-29")]),
    "clean_phone": ('''def clean_phone(text):
    """German numbers in one form: +49891234. They come with 0049, +49, (0) or 0."""
    return text.replace(" ", "")''', [
        (("+49 89 1234",), "+49891234"), (("0049 89 1234",), "+49891234"),
        (("089 1234",), "+49891234"), (("+49 (0)89 12-34",), "+49891234"),
        (("(089) 12 34",), "+49891234")]),
    "is_open": ('''def is_open(hours, day, time):
    """hours is like: Mo-Fr 09:00-17:00, Sa 10:00-14:00. Closed from the last minute."""
    return day in hours and time in hours''', [
        (("Mo-Fr 09:00-17:00, Sa 10:00-14:00", "We", "12:00"), True),
        (("Mo-Fr 09:00-17:00, Sa 10:00-14:00", "Sa", "15:00"), False),
        (("Mo-Fr 09:00-17:00", "Su", "12:00"), False),
        (("Mo-Fr 09:00-17:00", "Fr", "17:00"), False),
        (("Tu 09:00-12:00, Th-Sa 13:00-18:00", "Fr", "13:00"), True)]),
}
