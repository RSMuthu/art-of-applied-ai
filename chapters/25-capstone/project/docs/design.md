# A copilot for Tallybook's support

Design, 7 December 2026. Written by Mira. Read and argued about by Dunja, Jo and Emre. Changed on 11 December: step 3, see decision 4.

## What for?

400 tickets a day, and five people who answer them. Four of ten tickets ask for something that's on a help page. A customer waits five hours for "Open Settings, Design".

We're done when a simple question has a right answer within two minutes, and a person has more time for the others.

## What we don't build

- No refunds, no changes in an account. The copilot reads, and it writes a text.
- No chat. Tickets come by mail, and they go back by mail.
- No answers about a break-in or about deleting data. A person writes them.

## The walls

| Wall | Who says so |
|---|---|
| Nothing goes out alone until Dunja turns the switch | Dunja |
| A customer never sees anything about another customer | Emre, and the law |
| No customer's words leave our servers | Contracts |
| If the copilot is down, support works as it did last year | Jo |

## How a ticket travels

1. It's stored, and the customer hears "got it". Only then does anything else happen.
2. Chapter 5's triage gives it a category and an urgency.
3. Code looks into four places: help pages, the account, the charges, known problems. It only sees the customer who wrote.
4. The model writes a draft from these facts, and names the page.
5. Code and one more question to the model look for reasons why a person should read it first: no page, a number from nowhere, a link, a promise.
6. No reason, a how-to question, and the switch is on for this customer? Then it goes out. In all other cases, it waits for a person, with the draft and the reasons.

If any step breaks, the ticket waits for a person without a draft.

## What we promise

| Promise | How we measure it |
|---|---|
| A simple question has an answer within two minutes | From "came" to "done", 95 of 100 |
| No wrong answer goes out alone more than once in 50 | Dunja reads 20 a week |
| No ticket is lost | Each one is answered, closed, or on somebody's list |

## What can go wrong

| What | Who notices | What happens |
|---|---|---|
| The model's server is down | Tickets wait with "broken" as the reason | People answer, as last year |
| A help page has something bad in it | The check for links and account numbers | A person reads the draft |
| 40 tickets at once after a bad release | The line grows | They wait, and none is lost |
| Someone changes the model | The exam, each night | The switch goes to 0 |
| One ticket breaks it each time | The limit of three tries | A person has it anyway |

We'll try each of these on a quiet Tuesday, before the first customer gets an answer.

## Open questions

- Does the copilot find the right page for tickets that are written badly? Mira, with 20 real ones.
- Who may turn the switch at the weekend? Dunja, until 14 December.
