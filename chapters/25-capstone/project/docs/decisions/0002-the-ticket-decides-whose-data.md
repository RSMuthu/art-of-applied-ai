# 2. The ticket decides whose data the model sees

7 December 2026, accepted.

**Situation.** The copilot needs to look at charges. A tool called `charges(customer)` would let the model choose the customer, and a ticket could talk it into choosing another one.

**Decision.** The tool has no such field. We start the server for one ticket, and it only knows the customer who wrote it.

**What we give up.** An accountant who writes from their own address can't be helped by the copilot. A person has to do that.

**When we look again.** When accountants get logins of their own.
