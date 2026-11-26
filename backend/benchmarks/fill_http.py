from typing import cast
from uuid import NAMESPACE_URL, uuid5

import httpx
from fill_observations import CaseAudit, audit
from fill_response import Result
from observations import Case


def fetch(client: httpx.Client, api: str, case: Case) -> CaseAudit:
    session_id = str(uuid5(NAMESPACE_URL, f"needle/evaluation/fill-e1b/{case.id}"))
    try:
        response = client.post(
            f"{api.rstrip('/')}/evaluation/search",
            json={"query": case.query, "engine": "smart", "session_id": session_id},
        )
        response.raise_for_status()
        result = cast(Result, response.json())
        if (result["engine"], result["query"], result["session_id"]) != (
            "smart",
            case.query,
            session_id,
        ):
            raise ValueError("response engine, query or session does not match the request")
        return audit(case, result)
    except httpx.HTTPStatusError as exc:
        status, error = "http_error", f"HTTP {exc.response.status_code}"
    except httpx.RequestError as exc:
        status, error = "request_error", f"{type(exc).__name__}: {exc}"
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        status, error = "response_error", f"{type(exc).__name__}: {exc}"
    return CaseAudit(case.id, case.query, status, case.acceptable, error=error)
