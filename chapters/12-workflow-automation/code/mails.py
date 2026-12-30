"""Twelve mails to accounts@kestrel-bikes.example, and what's right for each."""

# kind, the mail, and for an invoice: supplier, number, net, vat, total, IBAN
MAILS = [
    ("invoice", "Hello, please find our invoice for May. Invoice RT-2041 from Rad & "
     "Tat GmbH. 40 inner tubes at 6.50 each. Net 260.00, VAT 49.40, total 309.40 EUR. Pay "
     "to DE89 3704 0044 0532 0130 00 by 30 June.",
     ("Rad & Tat GmbH", "RT-2041", 260.0, 49.4, 309.4, "DE89370400440532013000")),
    ("invoice", "INVOICE no. 2026/118, Atelier Moreau, Lyon. Sign for the shop window. "
     "Amount without tax 1.450,00 EUR, TVA 290,00 EUR, amount due 1.740,00 EUR. IBAN "
     "FR14 2004 1010 0505 0001 3M02 606. Thank you!",
     ("Atelier Moreau", "2026/118", 1450.0, 290.0, 1740.0,
      "FR1420041010050500013M02606")),
    ("reminder", "Second reminder. Our invoice RT-1987 of 4 March over 512.00 EUR is "
     "still open. Please pay within 7 days. Rad & Tat GmbH", None),
    ("invoice", "Dear team, the coffee for the Lisbon office, as every month. Café "
     "Ribeira, invoice CR-77. Goods 96.00, VAT 12.48, together 108.48 EUR. Our account "
     "is PT50 0002 0123 1234 5678 9015 4.",
     ("Café Ribeira", "CR-77", 96.0, 12.48, 108.48, "PT50000201231234567890154")),
    ("question", "Hi, we're moving to a new bank in July. What do you need from us to "
     "change the account in your system? Best, Ines from Café Ribeira", None),
    ("invoice", "Van Dijk Transport, invoice VD-5530. 3 pallets Gdansk to Munich: "
     "1,180.00. Fuel surcharge: 94.40. Net 1,274.40, 21% VAT 267.62, total 1,542.02 "
     "EUR. NL91 ABNA 0417 1643 00, 14 days.",
     ("Van Dijk Transport", "VD-5530", 1274.4, 267.62, 1542.02, "NL91ABNA0417164300")),
    ("other", "Last chance! Office chairs, minus 40% until Friday. Click here for the "
     "catalogue.", None),
    ("invoice", "Invoice 88-A, Taller Vega. Repair of 2 cargo bikes, 310.00 plus 21% "
     "VAT 65.10. We have already taken off your deposit of 100.00, so please pay "
     "275.10 EUR. The invoice total is 375.10 EUR. ES91 2100 0418 4502 0005 1332",
     ("Taller Vega", "88-A", 310.0, 65.1, 375.1, "ES9121000418450200051332")),
    ("question", "Hello, did you receive our invoice VD-5530? We can't see a payment "
     "yet, but maybe it's on its way. Van Dijk Transport", None),
    ("invoice", "Credit where it's due: thanks for the big order! Invoice N-0932 by "
     "Nordlys AS. 60 front lights, net 1 740.00, VAT 435.00, total 2 175.00 EUR. IBAN "
     "NO93 8601 1117 947",
     ("Nordlys AS", "N-0932", 1740.0, 435.0, 2175.0, "NO9386011117947")),
    ("reminder", "Friendly reminder that invoice 2026/118 is due on Monday. If you have "
     "paid already, please ignore this mail. Atelier Moreau", None),
    ("invoice", "Metalworks Zielona, invoice MZ-311, 250 frames for the city bike. Net "
     "48,000.00, VAT 11,040.00, total 59,040.00 EUR. "
     "PL61 1090 1014 0000 0712 1981 2874. 30 days net.",
     ("Metalworks Zielona", "MZ-311", 48000.0, 11040.0, 59040.0,
      "PL61109010140000071219812874")),
]
FIELDS = ("supplier", "number", "net", "vat", "total", "iban")
INVOICES = [(text, dict(zip(FIELDS, right))) for kind, text, right in MAILS if right]

HARD = [(text, dict(zip(FIELDS, right))) for text, right in [
    # the net amount and the VAT have to be worked out
    ("Lindqvist Sadlar, invoice LS-208. 12 saddles at 34.50, 8 pairs of grips at 9.95, "
     "3 chains at 22.40. Total with 25% VAT: 701.00 EUR. SE45 5000 0000 0583 9825 7466",
     ("Lindqvist Sadlar", "LS-208", 560.8, 140.2, 701.0, "SE4550000000058398257466")),
    ("Invoice 5521 from Keller Druck. 2,000 flyers, 238.00 EUR including 19% VAT. "
     "DE75 5121 0800 1245 1261 99. Thanks!",
     ("Keller Druck", "5521", 200.0, 38.0, 238.0, "DE75512108001245126199")),
    # two rates
    ("Party for the shop in Munich, invoice FB-61, Feinkost Brandl. Food 200.00 plus 7% "
     "VAT 14.00. Tables and glasses 300.00 plus 19% VAT 57.00. Please pay 571.00 EUR to "
     "AT61 1904 3002 3457 3201.",
     ("Feinkost Brandl", "FB-61", 500.0, 71.0, 571.0, "AT611904300234573201")),
    # two totals
    ("De Smet Verf, invoice V-1190. Paint, net 1,000.00, VAT 210.00, 1,210.00 EUR. If you "
     "pay within 10 days, take off 3% and send 1,173.70 EUR. BE68 5390 0754 7034",
     ("De Smet Verf", "V-1190", 1000.0, 210.0, 1210.0, "BE68539007547034")),
    # two accounts, and the old one is closed
    ("Hansen Cykler, invoice 70443. Workshop stands, net 820.00, VAT 205.00, total "
     "1,025.00 EUR. Attention: our account GB82 WEST 1234 5698 7654 32 is closed. The new "
     "one is DK50 0040 0440 1162 43.",
     ("Hansen Cykler", "70443", 820.0, 205.0, 1025.0, "DK5000400440116243")),
    # three numbers that could be the invoice number
    ("Order 7751 for customer KB-4410, delivered on 12 May with note 90218. O'Brien "
     "Wheels, our invoice OB/457. Net 640.00, VAT 147.20, total 787.20 EUR. IE29 AIBK "
     "9311 5212 3456 78",
     ("O'Brien Wheels", "OB/457", 640.0, 147.2, 787.2, "IE29AIBK93115212345678")),
    # a bad scan
    ("lNVOlCE FZ-3O2 . Ferrari Zubeh0r . 20 bells . Net l80.00 . VAT 39.6O . Total "
     "2l9.60 EUR . lT60 X054 2811 1010 0000 0l23 456",
     ("Ferrari Zubehör", "FZ-302", 180.0, 39.6, 219.6, "IT60X0542811101000000123456")),
]]


def iban_ok(iban):
    """Every IBAN has two check digits, so a wrong letter is found without a bank."""
    iban = iban.replace(" ", "").upper()
    if not (iban.isalnum() and iban.isascii() and 15 <= len(iban) <= 34):
        return False
    return int("".join(str(int(c, 36)) for c in iban[4:] + iban[:4])) % 97 == 1


if __name__ == "__main__":
    for _, right in INVOICES + HARD:
        assert iban_ok(right["iban"]), right
        assert round(right["net"] + right["vat"] - right["total"], 2) == 0, right
    print(f"{len(MAILS)} mails, {len(INVOICES)} invoices, and {len(HARD)} hard ones")
