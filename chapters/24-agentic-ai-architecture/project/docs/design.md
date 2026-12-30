# Tolk answers mails for shops

Design, 10 December 2026. Written by Noor. Read and argued about by Emil, Lale and Sofia.

## What for?

Forty online shops get 12,000 mails a day. Most of them ask for something that a computer knows: where is my order, how do I send it back. Today the shops need nine minutes for an answer in the middle, and at the weekend two days.

We're done when a customer gets a right answer within a minute, or a person has the mail.

## What we don't build

- No chat on the website. That's another product.
- No answers about law, health or accidents. A person gets those at once.
- No model of our own (0003).

## The walls

| Wall | Who says so |
|---|---|
| Mails stay in the EU | Contracts with the shops |
| The models cost less than 10,000 dollars a month | Sofia, that's half of what the shops pay |
| Live before the summer sale | Contracts with six shops |
| Nobody works at night | Emil |

## How a mail travels

1. It lands in a queue. The shop's system gets an "I've got it" at once.
2. A small model reads it into a form: what does the customer want, which order?
3. Code checks the order, and that the mail comes from the customer who has ordered. Then it acts.
4. The small model writes the answer. If it isn't sure, the large one does.
5. A check reads the answer without the mail. Then it goes out, or to a person.
6. Everything else gets a draft from an agent that can only read, and a person sends it (0004).

Each step writes one line with the number of the mail, the shop, the tokens and the seconds.

## What it costs

`python -m support_design` works it out from `traffic.toml` and `prices.toml`. Look at the line about guesses first.

## What we promise

See `slo.toml`. If the budget for wrong answers is used up, nothing new goes live until it's better again. Lale and Emil have both signed that.

## What can go wrong

| What | What we do |
|---|---|
| The provider is down | Second provider, then the queue (0005) |
| Two machines answer each other | A shop is stopped at three times its normal month, and one customer gets five answers a day at most |
| A mail contains orders for the model | The model only fills in a form. Code acts |
| A customer sees the order of somebody else | Code compares the sender with the order, in one place |
| The answers get worse, and nobody notices | 200 answers a week are read by a person at the shop |

## Open questions

- Which second provider has servers in the EU and a price that we can pay? Emil, until 15 January.
- Is the share of mails for the large model really ten percent? Noor measures it in the first week.
