"""An old client, a client of today and one from the future meet our server."""

import json
import subprocess
import sys
from pathlib import Path

SERVER = [sys.executable, str(Path(__file__).with_name("server.py"))]
CALL = {"name": "read_ticket", "arguments": {"number": 4711}}


def talk(*messages):
    """Send each message as one line, and wait for the answer if it has an id."""
    with subprocess.Popen(SERVER, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True) as server:
        for message in messages:
            server.stdin.write(json.dumps({"jsonrpc": "2.0"} | message) + "\n")
            server.stdin.flush()
            reply = json.loads(server.stdout.readline()) if "id" in message else None
        server.stdin.close()
    return reply


def today(version):
    """Since July 2026, each request carries its version. There's no handshake."""
    return {"id": 1, "method": "tools/call", "params": CALL | {"_meta": {
        "io.modelcontextprotocol/protocolVersion": version,
        "io.modelcontextprotocol/clientCapabilities": {}}}}


def before(version):
    """Until then, client and server said hello first and agreed on a version."""
    hello = {"id": 1, "method": "initialize", "params": {
        "protocolVersion": version, "capabilities": {},
        "clientInfo": {"name": "old desk agent", "version": "1.4"}}}
    return (hello, {"method": "notifications/initialized"},
            {"id": 2, "method": "tools/call", "params": CALL})


if __name__ == "__main__":
    for label, reply in (
            ("2025-06-18, with a handshake", talk(*before("2025-06-18"))),
            ("2026-07-28, without one", talk(today("2026-07-28"))),
            ("2027-03-01, from the future", talk(today("2027-03-01")))):
        print(label)
        if "error" in reply:
            print(f"  error {reply['error']['code']}: {reply['error']['message']}")
            print(f"  {json.dumps(reply['error']['data'])}")
        else:
            print(f"  {reply['result']['content'][0]['text'].splitlines()[0]}")
