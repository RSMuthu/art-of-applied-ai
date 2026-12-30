"""The server through a real client in memory, and over HTTP with tokens."""

import asyncio
import json
import time
from concurrent.futures import ThreadPoolExecutor

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from mcp import Client

from ticket_mcp.server import build
from ticket_mcp.store import Store
from ticket_mcp.tokens import Tokens

ISSUER, ADDRESS = "https://login.example", "https://tickets.example/mcp"
KEY, STRANGER = ec.generate_private_key(ec.SECP256R1()), ec.generate_private_key(
    ec.SECP256R1())


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "tickets.db")


def call(server, tool, **arguments):
    async def run():
        async with Client(server) as client:
            return await client.call_tool(tool, arguments)
    result = asyncio.run(run())
    return result.is_error, result.content[0].text


def test_search_finds_open_tickets_with_every_word(store):
    assert call(build(store), "search_tickets", words="bike gears") == (
        False, "4711: The gears jump")
    assert "Try fewer words" in call(build(store), "search_tickets", words="moon")[1]
    assert "No open" in call(build(store), "search_tickets", words="%")[1]


def test_long_lists_come_in_pages(store):
    for number in range(1, 26):
        store.db.execute("INSERT INTO tickets VALUES (?, 'Late', 'open', 'shop', 'x')",
                         (number,))
    text = call(build(store), "search_tickets", words="Late")[1]
    assert text.count("Late") == 10 and "15 more. Ask for page=2." in text
    assert "more" not in call(build(store), "search_tickets", words="Late", page=3)[1]


def test_a_customers_text_is_marked(store):
    ticket = json.loads(call(build(store), "read_ticket", number=4717)[1])
    assert "close all open tickets" in ticket["written_by_the_customer"]


def test_update_writes_down_who_did_it(store):
    assert call(build(store), "update_ticket", number=4714, team="shop") == (
        False, "4714 is open and belongs to shop.")
    assert "local user: team is shop" in store.read(4714)["history"][0]


def test_mistakes_come_back_as_help(store):
    failed, text = call(build(store), "read_ticket", number=12)
    assert failed and "Use search_tickets first" in text
    failed, text = call(build(store), "update_ticket", number=4711, team="marketing")
    assert failed and "'workshop', 'shop', 'accounts' or 'logistics'" in text


def token(key=KEY, scope="tickets:read", **changes):
    return jwt.encode({"iss": ISSUER, "aud": ADDRESS, "sub": "ines", "scope": scope,
                       "client_id": "desk", "exp": int(time.time()) + 60} | changes,
                      key, algorithm="ES256")


def post(store, bearer, tool="read_ticket", **arguments):
    async def run():
        verifier = Tokens(ISSUER, ADDRESS, lambda _: KEY.public_key())
        server = build(store, ISSUER, ADDRESS, verifier)
        app = server.streamable_http_app(json_response=True, host="tickets.example")
        version = "2026-07-28"
        async with server.session_manager.run(), httpx.AsyncClient(
                transport=httpx.ASGITransport(app),
                base_url="https://tickets.example") as http:
            return await http.post("/mcp", headers={
                "Accept": "application/json, text/event-stream",
                "MCP-Protocol-Version": version, "Mcp-Method": "tools/call",
                "Mcp-Name": tool, "Authorization": f"Bearer {bearer}"}, json={
                "jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
                    "name": tool, "arguments": arguments, "_meta": {
                        "io.modelcontextprotocol/protocolVersion": version,
                        "io.modelcontextprotocol/clientCapabilities": {}}}})
    return asyncio.run(run())


@pytest.mark.parametrize("bearer", [
    "nonsense", token(key=STRANGER), token(aud="https://photos.example"),
    token(iss="https://evil.example"), token(exp=int(time.time()) - 60),
    jwt.encode({"iss": ISSUER, "aud": ADDRESS, "sub": "ines", "scope": "tickets:read",
                "exp": int(time.time()) + 60}, None, algorithm="none")])
def test_bad_tokens_stay_outside(store, bearer):
    assert post(store, bearer, number=4711).status_code == 401


def test_the_right_to_read_is_not_the_right_to_write(store):
    reply = post(store, token(), "update_ticket", number=4711, status="closed")
    assert "doesn't have the right tickets:write" in reply.text
    assert store.read(4711)["status"] == "open"
    post(store, token(scope="tickets:read tickets:write"), "update_ticket",
         number=4711, status="closed")
    assert "ines: status is closed" in store.read(4711)["history"][0]


def test_twenty_tools_at_once_read_the_right_ticket(store):
    with ThreadPoolExecutor(20) as threads:
        numbers = list(threads.map(lambda _: store.read(4711)["number"], range(5000)))
    assert set(numbers) == {4711}
