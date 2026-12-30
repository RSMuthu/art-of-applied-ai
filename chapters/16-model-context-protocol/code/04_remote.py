"""The same server on the network. Who may come in, and what may they do?"""

import asyncio
import sys
import time
from importlib import import_module
from pathlib import Path

import httpx
import jwt

sys.path.insert(0, str(Path(__file__).parent))
from mcp.server.auth.middleware.auth_context import get_access_token  # noqa: E402
from mcp.server.auth.provider import AccessToken  # noqa: E402
from mcp.server.auth.settings import AuthSettings  # noqa: E402
from mcp.server import MCPServer  # noqa: E402
from mcp.server.mcpserver.exceptions import ToolError  # noqa: E402

import tickets  # noqa: E402

HERE, LOGIN = "https://tickets.kestrel.example/mcp", "https://login.kestrel.example"
# ponytail: one shared key, so that the file runs alone. A real login server signs
# with its private key, and we fetch the public one from its address.
KEY = "only-for-this-example-and-not-for-production"


class Tokens:
    """Is this token real, still valid, and meant for this server?"""

    async def verify_token(self, token):
        try:
            claims = jwt.decode(token, KEY, algorithms=["HS256"], audience=HERE,
                                issuer=LOGIN, options={"require": ["exp", "sub"]})
        except jwt.InvalidTokenError:
            return None
        return AccessToken(token=token, client_id=claims["client_id"],
                           scopes=claims["scope"].split(), expires_at=claims["exp"],
                           resource=HERE, subject=claims["sub"])


mcp = MCPServer("Kestrel tickets", token_verifier=Tokens(), log_level="ERROR",
                auth=AuthSettings(issuer_url=LOGIN, resource_server_url=HERE,
                                  required_scopes=["tickets:read"],
                                  validate_token_resource=True))


@mcp.tool()
def read_ticket(number: int) -> str:
    """Read one ticket, with its status and its team."""
    return tickets.read(number)


@mcp.tool()
def assign_ticket(number: int, team: str) -> str:
    """Give a ticket to a team."""
    who = get_access_token()
    if "tickets:write" not in who.scopes:
        raise ToolError(f"{who.subject} may read tickets, and not change them.")
    return tickets.assign(number, team)


def token(sub="ines", scope="tickets:read", aud=HERE, seconds=300):
    """What the login server would give to a client after Ines has logged in."""
    return jwt.encode({"iss": LOGIN, "sub": sub, "aud": aud, "scope": scope,
                       "client_id": "desk-agent",
                       "exp": int(time.time()) + seconds}, KEY)


async def call(http, tool, arguments, bearer):
    version = "2026-07-28"
    return await http.post("/mcp", headers={
        "Accept": "application/json, text/event-stream", "Mcp-Method": "tools/call",
        "Mcp-Name": tool, "MCP-Protocol-Version": version,
        "Authorization": f"Bearer {bearer}"}, json={
        "jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
            "name": tool, "arguments": arguments, "_meta": {
                "io.modelcontextprotocol/protocolVersion": version,
                "io.modelcontextprotocol/clientCapabilities": {}}}})


async def main():
    app = mcp.streamable_http_app(json_response=True, host="tickets.kestrel.example")
    read, assign = ("read_ticket", {"number": 4711}), (
        "assign_ticket", {"number": 4711, "team": "shop"})
    async with mcp.session_manager.run(), httpx.AsyncClient(
            transport=httpx.ASGITransport(app), base_url=HERE[:-4]) as http:
        for label, (tool, arguments), bearer in (
                ("no token", read, None),
                ("a token for the photo server", read, token(aud="https://photos")),
                ("a token from yesterday", read, token(seconds=-86_400)),
                ("Ines reads", read, token()),
                ("Ines assigns", assign, token()),
                ("Tarik assigns", assign,
                 token("tarik", "tickets:read tickets:write"))):
            reply = await call(http, tool, arguments, bearer)
            text = "" if reply.status_code != 200 else reply.json()[
                "result"]["content"][0]["text"].splitlines()[0]
            print(f"{label:28} {reply.status_code}  {text[:54]}".rstrip())
            if bearer is None:  # where a client learns how to log in
                for part in reply.headers["www-authenticate"].split(", "):
                    print("   ", part)
        where = "/.well-known/oauth-protected-resource/mcp"
        print("\nand at that address:")
        for name, value in (await http.get(where)).json().items():
            print(f"  {name}: {value}")


if __name__ == "__main__":
    asyncio.run(main())
