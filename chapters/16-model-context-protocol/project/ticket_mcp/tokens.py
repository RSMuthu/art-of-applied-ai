"""Is this token real, still valid, and meant for this server?"""

import jwt
from mcp.server.auth.provider import AccessToken


class Tokens:
    """`find_key` gets the token and returns the public key that should have signed it.

    In production that's `jwt.PyJWKClient(url).get_signing_key_from_jwt`, which reads
    the keys of the login server and keeps them for a while.
    """

    def __init__(self, issuer, address, find_key):
        self.issuer, self.address, self.find_key = issuer, address, find_key

    async def verify_token(self, token):
        try:
            claims = jwt.decode(
                token, self.find_key(token), algorithms=["ES256", "RS256"],
                audience=self.address, issuer=self.issuer,
                options={"require": ["exp", "sub", "aud", "iss"]})
        except jwt.PyJWTError:
            return None  # the client learns only that it wasn't good enough
        return AccessToken(
            token=token, client_id=claims.get("client_id", ""), subject=claims["sub"],
            scopes=claims.get("scope", "").split(), expires_at=int(claims["exp"]),
            resource=self.address)
