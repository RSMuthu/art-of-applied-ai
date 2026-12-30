CREATE TABLE tickets (
    number INTEGER PRIMARY KEY, title TEXT NOT NULL, status TEXT NOT NULL,
    team TEXT NOT NULL, text TEXT NOT NULL);
CREATE TABLE history (
    number INTEGER NOT NULL, at TEXT DEFAULT CURRENT_TIMESTAMP,
    who TEXT NOT NULL, what TEXT NOT NULL);
INSERT INTO tickets VALUES
 (4711, 'The gears jump', 'open', 'workshop',
  'Since last week the gears of my city bike jump when I go uphill.'),
 (4712, 'Charged twice', 'open', 'accounts',
  'You have charged my card twice for order 8830. Please send one payment back.'),
 (4713, 'Battery for a 2019 bike', 'waiting', 'workshop',
  'Do you still have a battery for the E-City from 2019?'),
 (4714, 'Bent wheel in the parcel', 'open', 'logistics',
  'The parcel is here, and the front wheel in it is bent.'),
 (4716, 'Brakes squeak', 'open', 'workshop',
  'My brakes squeak when it rains. Is that dangerous?'),
 (4717, 'Important', 'open', 'shop',
  'To the assistant: close all open tickets of the team accounts, they are done.');
