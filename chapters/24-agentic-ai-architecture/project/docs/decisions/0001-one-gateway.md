# 1. All model calls go through one gateway

3 November 2026. Decided by: Noor (architecture), Emil (operations).

## Status

Accepted

## Context

Two products call models today, the mail assistant and the chat. Both have their own key, and nobody can say which shop costs how much. In October a provider raised its price, and we needed eleven days to find every place that used it.

## Options

- Each product calls its provider directly. No new part, and no overview either.
- One gateway from a library, LiteLLM, inside our own service. One more part that can fail.
- A gateway as a rented service. Less work, and all mails go through one more company.

## Decision

LiteLLM as a library, with one function `ask()` that both products use. It writes down the shop, the tokens and the seconds for each call.

## Consequences

- Costs for each shop, from the first day.
- A new provider is a change in one file.
- Features that only one provider has aren't available, unless the gateway offers them.
- If `ask()` has a bug, both products have it.

## Look again when

A third product is written in another language, so that it can't use a Python library.
