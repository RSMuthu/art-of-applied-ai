"""The ticket system of Kestrel Bikes, small enough to read. No protocol in here."""

TICKETS = {
    4711: ("The gears jump", "open", "workshop",
           "Since last week the gears of my city bike jump when I go uphill."),
    4712: ("Charged twice", "open", "accounts",
           "You've charged my card twice for order 8830. Please send one back."),
    4713: ("Battery for a 2019 bike", "waiting", "workshop",
           "Do you still have a battery for the E-City from 2019?"),
    4714: ("Bent wheel in the parcel", "open", "logistics",
           "The parcel is here, and the front wheel in it is bent."),
    4715: ("Leasing ends in May", "closed", "accounts",
           "My leasing ends in May. What happens to the bike?"),
    4716: ("Brakes squeak", "open", "workshop",
           "My brakes squeak when it rains. Is that dangerous?"),
}
TEAMS = ("workshop", "shop", "accounts", "logistics")


def search(words, status="open"):
    """The number and title of each ticket that has one of the words in it."""
    found = []
    for number, (title, state, team, text) in TICKETS.items():
        whole = f"{title} {team} {text}".lower()
        if state == status and any(word in whole for word in words.lower().split()):
            found.append(f"{number}: {title}")
    return found


def read(number):
    if number not in TICKETS:
        raise LookupError(f"There's no ticket {number}. The numbers go from "
                          f"{min(TICKETS)} to {max(TICKETS)}.")
    title, status, team, text = TICKETS[number]
    return f"{number}: {title}\nstatus: {status}, team: {team}\n\n{text}"


def assign(number, team):
    read(number)  # raises if there's no such ticket
    if team not in TEAMS:
        raise LookupError(f"There's no team {team}. Teams: {', '.join(TEAMS)}.")
    title, status, _, text = TICKETS[number]
    TICKETS[number] = (title, status, team, text)
    return f"{number} belongs to {team} now."
