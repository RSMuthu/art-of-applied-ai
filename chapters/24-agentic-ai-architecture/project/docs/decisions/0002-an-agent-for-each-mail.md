# 2. An agent answers each mail

4 November 2026. Decided by: Noor (architecture), Lale (product).

## Status

Replaced by 0004

## Context

Customers write about anything. We didn't want to foresee every kind of mail, and the demo with an agent looked great.

## Options

- An agent with tools for orders, returns and stock.
- A fixed workflow that reads, looks up and writes.

## Decision

The agent. It decides which tool it needs, and when it's done.

## Consequences

- New kinds of mails work without new code.
- The number of calls for a mail isn't known before.
- Returns are started by a model, and they can't be undone.

## Look again when

We've seen a thousand real mails.
