from src.pii_archive_service import DiagnosticDocument, redact_before_archive


class RecordingClient:
    def __init__(self):
        self.documents = []

    def redact(self, document):
        self.documents.append(document)
        return "redacted-pdf-reference"


def test_archive_decision_uses_redacted_pdf_and_keeps_document_identity():
    client = RecordingClient()
    source = DiagnosticDocument("release-17", "encoded-source", ("email",))

    decision = redact_before_archive(source, client)

    assert decision == type(decision)("release-17", "redacted-pdf-reference", True)
    assert client.documents == [source]
