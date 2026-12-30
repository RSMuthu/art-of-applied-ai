INSERT INTO accounts VALUES
 (1, 'Harbour Bakery', 'ines@harbour.example', 'Team', 5, 'active', 'Ines Prado'),
 (2, 'Fjord Bikes', 'lars@fjord.example', 'Solo', 1, 'active', 'Lars Dahl'),
 (3, 'Mokoena Legal', 'thandi@mokoena.example', 'Team', 7, 'active', 'Thandi Mokoena'),
 (4, 'Studio Weber', 'jan@weber.example', 'Solo', 1, 'cancelled', 'Jan Weber');
INSERT INTO charges (account, day, dollars, what) VALUES
 (1, '2026-11-03', 39, 'Team, November'), (1, '2026-12-03', 39, 'Team, December'),
 (1, '2026-12-03', 39, 'Team, December'),
 (2, '2026-11-15', 19, 'Solo, November'), (2, '2026-12-15', 19, 'Solo, December'),
 (3, '2026-11-20', 49, 'Team, November, 2 more users'),
 (3, '2026-12-20', 49, 'Team, December, 2 more users'),
 (4, '2026-10-08', 19, 'Solo, October');
INSERT INTO incidents VALUES
 ('2026-12-21', 'open', 'The Pay now button shows an empty page for some clients. We are working on it, and there is no fix yet.'),
 ('2026-12-14', 'fixed', 'PDF files cut off the last line of long invoices. Fixed on 16 December.');
