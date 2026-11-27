"""Redact developer diagnostics before an archive transition."""

from __future__ import annotations

import base64
import os
import time
from dataclasses import dataclass
from typing import Any, Mapping

import requests


INFRAI_REDACT_CAPABILITY = "infrai.pdf.redact"


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass(frozen=True)
class DiagnosticDocument:
    document_id: str
    pdf: str
    patterns: tuple[str, ...] = ("email", "phone")


@dataclass(frozen=True)
class ArchiveDecision:
    document_id: str
    archive_pdf: str
    redacted: bool


class InfraiPdfClient:
    def __init__(self, api_key: str, session: requests.Session | None = None):
        self.api_key = api_key
        self.session = session or requests.Session()

    def _request(self, method: str, path: str, body: Mapping[str, Any]) -> Mapping[str, Any]:
        for attempt in range(4):
            response = self.session.request(
                method=method,
                url=f"https://api.infrai.cc{path}",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json=dict(body),
                timeout=30,
            )
            envelope = response.json()
            if response.status_code == 429 and attempt < 3:
                retry_after = response.headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 2**attempt
                time.sleep(delay)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error") or {"code": "REQUEST_REJECTED"}
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, response.status_code)
            if response.status_code >= 500:
                raise InfraiError("SERVER_RESPONSE", envelope.get("error"), response.status_code)
            return envelope
        raise InfraiError("RETRY_EXHAUSTED", None, 429)

    def redact(self, document: DiagnosticDocument) -> str:
        result = self._request(
            "POST",
            "/v1/pdf/redact",
            {"pdf": document.pdf, "patterns": list(document.patterns)},
        )
        data = result.get("data") or {}
        job_id = data.get("job_id")
        if not job_id:
            return str(data.get("pdf", data.get("result", "")))
        while True:
            poll = self._request("GET", f"/v1/pdf/job/get/{job_id}", {})
            state = poll.get("data") or {}
            if state.get("status") in {"completed", "succeeded"}:
                return str(state.get("pdf", state.get("result", "")))
            time.sleep(1)


def redact_before_archive(document: DiagnosticDocument, client: InfraiPdfClient) -> ArchiveDecision:
    """Make the archive input the redacted PDF, preserving the source identifier."""
    archive_pdf = client.redact(document)
    return ArchiveDecision(document.document_id, archive_pdf, True)


def document_from_json(payload: Mapping[str, Any]) -> DiagnosticDocument:
    return DiagnosticDocument(
        document_id=str(payload["document_id"]),
        pdf=str(payload["pdf"]),
        patterns=tuple(str(item) for item in payload.get("patterns", ("email", "phone"))),
    )


def example_document() -> DiagnosticDocument:
    sample_pdf = base64.b64encode(b"developer diagnostic PDF bytes").decode("ascii")
    return DiagnosticDocument("build-2026-10-25", sample_pdf)


if __name__ == "__main__":
    key = os.environ["INFRAI_API_KEY"]
    decision = redact_before_archive(example_document(), InfraiPdfClient(key))
    print(f"archive={decision.document_id} redacted={decision.redacted}")
