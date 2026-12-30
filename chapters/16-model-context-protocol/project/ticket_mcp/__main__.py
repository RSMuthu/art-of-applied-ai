"""python -m ticket_mcp           for a program on this machine, over stdio
python -m ticket_mcp --http    for the network, with a token for each request"""

import os
import sys

import jwt

from ticket_mcp.server import build
from ticket_mcp.store import Store
from ticket_mcp.tokens import Tokens

store = Store(os.getenv("TICKETS_DB", "tickets.db"))
if sys.argv[1:] == ["--http"]:
    # No defaults: a server that starts without a login server would let everybody in.
    issuer, address = os.environ["TICKETS_ISSUER"], os.environ["TICKETS_ADDRESS"]
    keys = jwt.PyJWKClient(os.environ["TICKETS_KEYS_URL"])
    verifier = Tokens(issuer, address, keys.get_signing_key_from_jwt)
    build(store, issuer, address, verifier).run(
        "streamable-http", port=int(os.getenv("PORT", "8016")), json_response=True)
else:
    build(store).run()
