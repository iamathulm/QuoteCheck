"""The published eval report."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import TypeAdapter

from quotecheck.api.auth import current_user

router = APIRouter(prefix="/api/evals", tags=["evals"], dependencies=[Depends(current_user)])

_JSON = TypeAdapter(dict[str, Any])


@router.get("/latest")
def latest(request: Request) -> dict[str, Any]:
    """The report on the held-out cases, as committed with the code."""
    path = request.app.state.settings.evals_results_dir / "heldout.json"
    if not path.is_file():
        raise HTTPException(404, "No eval report yet")
    return _JSON.validate_json(path.read_bytes())
