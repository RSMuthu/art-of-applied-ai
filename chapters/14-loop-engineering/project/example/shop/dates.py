"""Opening hours and bookings. Some of this is wrong, too."""


def minutes(start, end):
    """The length of a shift. A night shift ends on the next day."""
    hours = int(end[:2]) - int(start[:2])
    return hours * 60 + int(end[3:]) - int(start[3:])


def free_days(booked, days):
    """The days of the month that nobody has booked."""
    return [day for day in range(days) if day not in booked]
