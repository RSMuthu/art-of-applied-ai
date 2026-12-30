# 5. If the model is down, a second one answers, and then a person

8 December 2026. Decided by: Noor (architecture), Emil (operations).

## Status

Accepted

## Context

A provider was away for 40 minutes on 24 November. 330 mails were lost, since we tried each one four times and then gave up.

## Options

- Try again, and longer.
- A second provider, asked after the first one has failed.
- Keep the mails in a queue, and answer them later.

## Decision

The second and the third together. After five failures in a row, all mails go to the second provider for a minute. If that one fails as well, the mail stays in the queue, and the shop sees it. Only the gateway tries again, and only once.

## Consequences

- We test each prompt with two models, always.
- In an outage the answers are a bit worse, and nobody waits for an hour.
- We need a contract with a second company in the EU.

## Look again when

The second model has answered less than ten mails in half a year.
