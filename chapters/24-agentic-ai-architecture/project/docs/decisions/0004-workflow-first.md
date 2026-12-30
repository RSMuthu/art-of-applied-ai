# 4. A workflow answers, and an agent only gets the rest

1 December 2026. Decided by: Noor (architecture), Lale (product).

## Status

Accepted

## Context

It replaces 0002. We've read a thousand real mails now. Four kinds make up 86 percent: where is it, I want to send it back, change my address, I need a receipt. The agent called the wrong tool now and then, and once it started a return that nobody had asked for.

## Options

- Keep the agent, and improve its prompt.
- A workflow for the four kinds, and a person for all others.
- A workflow for the four kinds, and an agent that writes a draft for a person for all others.

## Decision

The third one. The model reads the mail into a form, code decides and acts, and the model writes the answer. The agent has only tools that read.

## Consequences

- The four kinds cost three calls, always.
- A model can't start a return any more. Code does, after it has checked the order.
- A fifth kind needs new code, and somebody who notices it. We count the kinds each month.

## Look again when

The four kinds are less than 70 percent of all mails.
