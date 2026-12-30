"""Twelve receipts, as people paste them, and the record behind each one."""

CATEGORIES = ["travel", "meals", "software", "office", "other"]

RECEIPTS = [
    ("Taxi Berlin, 14 March 2026, ride to the client. Total EUR 23.40, card.",
     ("Taxi Berlin", 23.40, "EUR", "2026-03-14", "travel")),
    ("LUIGI'S\n2x pasta 24,00\n1x water 3,50\nTOTAL 27,50 EUR\n02.04.2026",
     ("Luigi's", 27.50, "EUR", "2026-04-02", "meals")),
    ("Invoice from Figma, Inc. Date: May 1, 2026. 3 seats x $15.00. Amount due: $45.00",
     ("Figma", 45.00, "USD", "2026-05-01", "software")),
    ("Office Depot 06/03/2026 paper, pens, stapler. Subtotal $31.20 Tax $2.50 "
     "Total $33.70", ("Office Depot", 33.70, "USD", "2026-06-03", "office")),
    ("Rail ticket London to Leeds, 9 Feb 2026, £58.00 (incl. £2.00 booking fee)",
     ("Rail ticket", 58.00, "GBP", "2026-02-09", "travel")),
    ("Dinner with ACME, Hotel Adler, 2026-01-22, 1.240,00 EUR, tip not included",
     ("Hotel Adler", 1240.00, "EUR", "2026-01-22", "meals")),
    ("GitHub, Jan 5 2026, Team plan, 10 users, USD 40.00/month",
     ("GitHub", 40.00, "USD", "2026-01-05", "software")),
    ("Parcel to Madrid, Deutsche Post, 11.3.2026, 18,49 €",
     ("Deutsche Post", 18.49, "EUR", "2026-03-11", "office")),
    ("Flight BCN-MUC, Lufthansa, 30 April 2026. Fare 142.00 + taxes 61.35 = "
     "203.35 EUR", ("Lufthansa", 203.35, "EUR", "2026-04-30", "travel")),
    ("Coffee & cake, Cafe Nero, 12 Jun 2026, £9.80, paid cash",
     ("Cafe Nero", 9.80, "GBP", "2026-06-12", "meals")),
    ("Flowers for the reception, Bloom & Co, 3 May 2026, $64.99",
     ("Bloom & Co", 64.99, "USD", "2026-05-03", "other")),
    ("Notion Labs 2026-02-28 annual plan $96.00, discount -$16.00, charged $80.00",
     ("Notion", 80.00, "USD", "2026-02-28", "software")),
]
