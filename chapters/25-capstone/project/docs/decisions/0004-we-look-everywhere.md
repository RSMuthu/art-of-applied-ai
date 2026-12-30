# 4. The copilot looks into all four places, every time

11 December 2026, accepted. Takes the place of decision 3.

**Situation.** Decision 3 let the model choose where it looks. The exam has tried both ways with the same 20 tickets. If the model chooses, 12 of 20 come out as Dunja wants them. If we fetch everything, it's 19 of 20, with fewer calls to the model. When it chose, it typically looked in one place and said "enough". For a double charge, it read the charges and not the page about refunds.

**Decision.** Code looks into all four places for each ticket. The model gets the facts, and writes.

**What we give up.** A fifth place would make each ticket slower and each prompt longer, even if hardly anybody needs it. And the copilot searches the help pages only once, with the customer's own words.

**When we look again.** If the facts for one ticket are longer than 3,000 tokens, or if we change the model. Then the exam tries both again.
