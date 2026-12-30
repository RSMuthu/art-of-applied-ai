# 3. The copilot looks things up in a loop with at most four rounds

8 December 2026. Replaced by decision 4 on 11 December.

**Situation.** Some tickets need a help page, others need the charges and the account. We could always fetch all four, or let the model choose.

**Decision.** The model chooses, one place at a time. Code stops it after four rounds, and as soon as it wants the same thing twice.

**What we give up.** Fixed steps would be easier to test, and always take the same time.

**When we look again.** If the exam says that it chooses badly, or if we get a fifth and a sixth place to look.
