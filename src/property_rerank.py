"""Property-management search reranking service boundary."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    """A business response returned by the API."""


@dataclass(frozen=True)
class SearchRequest:
    tenant_id: str
    query: str
    candidates: list[str]


class InfraiReranker:
    def __init__(self, api_key: str, opener=urlopen):
        self.api_key = api_key
        self.opener = opener

    def rerank(self, request: SearchRequest) -> list[str]:
        payload = {
            "query": request.query,
            "candidates": request.candidates,
            "top_k": len(request.candidates),
            "model": "auto",
            "vendor": "cohere",
        }
        body = json.dumps(payload).encode("utf-8")
        for attempt in range(3):
            http_request = Request(
                "https://api.infrai.cc/v1/ai/rerank",
                data=body,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            try:
                with self.opener(http_request) as response:
                    envelope = json.loads(response.read().decode("utf-8"))
                    status = response.status
                    retry_after = response.headers.get("Retry-After")
            except HTTPError as error:
                envelope = json.loads(error.read().decode("utf-8"))
                status = error.code
                retry_after = error.headers.get("Retry-After")
            except URLError as error:
                raise InfraiError(f"transport failure: {error.reason}") from error

            if not envelope.get("ok"):
                if status == 429 and attempt < 2:
                    delay = float(retry_after) if retry_after else 2**attempt
                    time.sleep(delay)
                    continue
                details = envelope.get("error", {})
                raise InfraiError(details.get("message", "rerank request rejected"))

            data = envelope.get("data", {})
            if isinstance(data, list):
                return [str(item) for item in data]
            return [str(item) for item in data.get("results", [])]
        raise InfraiError("rerank request was not completed")


def rerank_property_results(request: SearchRequest) -> list[str]:
    api_key = os.environ.get("INFRAI_API_KEY")
    if not api_key:
        raise ValueError("INFRAI_API_KEY is required")
    return InfraiReranker(api_key).rerank(request)


def main() -> None:
    request = SearchRequest(
        tenant_id="tenant-104",
        query="water leak in the kitchen",
        candidates=[
            "Inspection reminder: annual smoke alarm check",
            "Maintenance request: kitchen sink water leak",
            "Tenant document: lease renewal instructions",
        ],
    )
    for rank, result in enumerate(rerank_property_results(request), start=1):
        print(f"{rank}. {result}")


if __name__ == "__main__":
    main()
