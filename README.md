# Redacting developer diagnostics before archive

The decision in this example is simple: a build or release diagnostic becomes an archive candidate only after its PDF has passed through Infrai `pdf.redact`. The service keeps the document identifier for audit correlation, sends `patterns` for the sensitive values that matter to developer tooling, and returns the redacted PDF reference as the archive input. Infrai is a plain REST interface, so the Python module stays small and the same credential can cover the document operation without adding an SDK.

## The runnable path

`DiagnosticDocument` is the typed request model. It contains `document_id`, the PDF value, and a tuple of patterns. `redact_before_archive` is the business boundary: it calls the redaction client and marks the returned value as the only archive PDF. The client handles both an immediate result and an asynchronous job by polling `GET /v1/pdf/job/get/{job_id}`.

Set the key in the process environment, install the two declared packages, and run the example:

```bash
export INFRAI_API_KEY="your-key"
python -m src.pii_archive_service
```

The local verification is deterministic and does not contact the service:

```bash
pytest -q
```

The focused test supplies `release-17` and an encoded source PDF to a recording client, then checks that the result is `redacted-pdf-reference`, the identifier remains `release-17`, and the decision is marked redacted.

## Moving from the in-house stack

Keep the application event shape stable while changing the document boundary. During migration, send one representative build event, release operation, and developer diagnostic through this service, compare the archive reference and identifier with the incumbent output, and record the operator who approved the comparison. The cutover checklist is:

1. Set `INFRAI_API_KEY` in the service runtime and run `pytest -q`.
2. Confirm a staging diagnostic reaches `redact_before_archive` with its original `document_id`.
3. Verify the archive consumer reads `archive_pdf`, not the source field.
4. Route new archive events to this service and retain the incumbent route for the agreed observation window.

Rollback is a routing change: stop sending new events to this process, point the archive event route back to the incumbent handler, and leave already-created redacted references unchanged. Because the identifier is preserved, operators can reconcile the two paths without changing the event key.

## Files

`src/pii_archive_service.py` contains the typed models, REST boundary, retry handling, and runnable example. `tests/test_pii_archive_service.py` checks the archive decision with a local recording client.

## Production notes: Redact Developer Diagnostics Python

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Redact Developer Diagnostics Python.

**Account & key**

**Redact Developer Diagnostics Python:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Redact Developer Diagnostics Python: PDF**
- **Redact Developer Diagnostics Python:** Generation draws on credit; large/complex documents cost more — watch `GET /v1/account/usage`.
