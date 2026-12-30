# 3. We buy the model, and rent no GPUs

12 November 2026. Decided by: Noor (architecture), Emil (operations), Sofia (finance).

## Status

Accepted

## Context

An open model on our own GPUs would keep all mails in the house. The contracts with the shops ask for the EU, and not for our own house. Nobody in operations can be called at night.

## Options

- A small model over an API with servers in the EU: about 650 dollars a month.
- An open model of the same size on two rented GPUs: about 9,400 dollars a month, with a quarter of a person who looks after them.
- Our own servers: cheaper after two years, and ready in forty weeks.

## Decision

The API with servers in the EU.

## Consequences

- We're live before the summer sale.
- If the provider is down, we need a second one, see 0005.
- The provider can switch off a model. We need our own exam for each new version.

## Look again when

We need more than 50 billion tokens a month, or a contract forbids that a third company reads the mails.
