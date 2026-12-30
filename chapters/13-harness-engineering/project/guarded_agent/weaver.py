"""The same agent under HarnessWeaver. The rules are in harness.yaml."""

from pathlib import Path

import harnessweaver as hw

SPEC = Path(__file__).parents[1] / "harness.yaml"
OWNER = hw.Principal(id="marek", roles=("owner",))


async def run(task, ask_person, harness=None, roles=()):
    harness = harness or hw.load(SPEC)
    who = hw.Principal(id="lena", roles=roles)
    result = await harness.run("files", task, principal=who)
    while result.approval:  # the run waits, for a second or for a week
        call = result.approval.call
        yes = ask_person(call.name, call.arguments)
        result = await harness.approve(result.run_id, result.approval.approval_id,
                                       "approve" if yes else "reject", approver=OWNER)
    return result
