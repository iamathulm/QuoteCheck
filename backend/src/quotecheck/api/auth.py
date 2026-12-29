"""Bearer tokens from settings, each tied to a name and a role."""

from collections.abc import Callable
from secrets import compare_digest
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel

from quotecheck.config import Role

_bearer = HTTPBearer(auto_error=False)


class User(BaseModel):
    name: str
    role: Role


def current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User:
    if credentials:
        # Bytes, because compare_digest rejects text outside ASCII.
        sent = credentials.credentials.encode()
        for entry in request.app.state.settings.tokens:
            if compare_digest(sent, entry.token.get_secret_value().encode()):
                return User(name=entry.name, role=entry.role)
    raise HTTPException(401, "Missing or invalid token", headers={"WWW-Authenticate": "Bearer"})


def require_role(role: Role) -> Callable[..., User]:
    def check(user: Annotated[User, Depends(current_user)]) -> User:
        if user.role != role:
            raise HTTPException(403, f"This needs the {role} role")
        return user

    return check
