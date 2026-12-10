"""Unit tests for the document processing pipeline."""
import pytest
import uuid


def test_text_chunking():
    from ai.ingestion.document_processor import DocumentProcessor
    processor = DocumentProcessor()
    text = "word " * 200  # 1000 chars
    chunks = processor._chunk_text(text, chunk_size=100, overlap=20)
    assert len(chunks) > 1
    for chunk in chunks:
        assert len(chunk) <= 100 + 20  # allow for word boundaries


def test_process_plain_text():
    from ai.ingestion.document_processor import DocumentProcessor
    processor = DocumentProcessor()
    content = b"Hello world. " * 100
    doc_id = str(uuid.uuid4())
    ws_id = str(uuid.uuid4())
    result = processor.process(content, "test.txt", doc_id, ws_id)
    assert result.document_id == doc_id
    assert len(result.chunks) > 0
    assert all(c.content for c in result.chunks)


def test_process_csv():
    from ai.ingestion.document_processor import DocumentProcessor
    import io
    processor = DocumentProcessor()
    csv_content = "name,age,city\nAlice,30,NYC\nBob,25,LA\n" * 10
    result = processor.process(csv_content.encode(), "data.csv", "id1", "ws1")
    assert len(result.chunks) > 0
    assert result.chunks[0].content_type == "table"


def test_chunk_metadata_is_preserved():
    from ai.ingestion.document_processor import DocumentProcessor
    processor = DocumentProcessor()
    content = b"Test content " * 50
    result = processor.process(content, "doc.txt", "doc-id", "ws-id")
    for i, chunk in enumerate(result.chunks):
        assert chunk.chunk_index == i


def test_empty_document():
    from ai.ingestion.document_processor import DocumentProcessor
    processor = DocumentProcessor()
    result = processor.process(b"   \n  ", "empty.txt", "id", "ws")
    # Should produce no chunks (or handle gracefully)
    assert isinstance(result.chunks, list)
