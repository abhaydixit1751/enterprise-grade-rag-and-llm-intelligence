"""Document processing pipeline: parse → chunk → embed → index."""
from __future__ import annotations

import io
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class DocumentChunkData:
    content: str
    chunk_index: int
    page_number: Optional[int] = None
    section_title: Optional[str] = None
    content_type: str = "text"
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ProcessedDocument:
    document_id: str
    workspace_id: str
    chunks: List[DocumentChunkData]
    page_count: Optional[int] = None
    has_ocr: bool = False
    ocr_confidence: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class DocumentProcessor:
    """Dispatches to the appropriate parser based on file type."""

    def process(self, file_bytes: bytes, filename: str, document_id: str, workspace_id: str,
                chunk_size: int = 512, chunk_overlap: int = 64) -> ProcessedDocument:
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "txt"
        if ext == "pdf":
            return self._process_pdf(file_bytes, document_id, workspace_id, chunk_size, chunk_overlap)
        elif ext == "docx":
            return self._process_docx(file_bytes, document_id, workspace_id, chunk_size, chunk_overlap)
        elif ext in ("png", "jpg", "jpeg", "webp"):
            return self._process_image(file_bytes, document_id, workspace_id, filename)
        elif ext == "csv":
            return self._process_csv(file_bytes, document_id, workspace_id)
        elif ext == "xlsx":
            return self._process_xlsx(file_bytes, document_id, workspace_id)
        else:
            return self._process_text(file_bytes, document_id, workspace_id, chunk_size, chunk_overlap)

    def _chunk_text(self, text: str, chunk_size: int, overlap: int) -> List[str]:
        """Fixed-size character chunking with overlap."""
        if not text.strip():
            return []
        chunks, start = [], 0
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            start = end - overlap
            if start >= len(text):
                break
        return chunks

    def _process_pdf(self, data: bytes, doc_id: str, ws_id: str,
                     chunk_size: int, overlap: int) -> ProcessedDocument:
        chunks = []
        page_count = 0
        try:
            import fitz  # PyMuPDF
            doc = fitz.open(stream=data, filetype="pdf")
            page_count = len(doc)
            for page_num, page in enumerate(doc, start=1):
                text = page.get_text("text")
                if not text.strip():
                    # OCR fallback
                    text = self._ocr_page(page)
                for i, chunk_text in enumerate(self._chunk_text(text, chunk_size, overlap)):
                    chunks.append(DocumentChunkData(
                        content=chunk_text,
                        chunk_index=len(chunks),
                        page_number=page_num,
                        content_type="text",
                    ))
        except Exception as e:
            chunks.append(DocumentChunkData(
                content=f"[PDF processing error: {e}]",
                chunk_index=0,
            ))

        return ProcessedDocument(
            document_id=doc_id, workspace_id=ws_id,
            chunks=chunks, page_count=page_count,
        )

    def _ocr_page(self, page) -> str:
        try:
            import fitz, pytesseract
            from PIL import Image
            pix = page.get_pixmap(dpi=200)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            return pytesseract.image_to_string(img)
        except Exception:
            return ""

    def _process_docx(self, data: bytes, doc_id: str, ws_id: str,
                      chunk_size: int, overlap: int) -> ProcessedDocument:
        chunks = []
        try:
            import docx
            document = docx.Document(io.BytesIO(data))
            full_text = "\n".join(p.text for p in document.paragraphs if p.text.strip())
            for i, chunk_text in enumerate(self._chunk_text(full_text, chunk_size, overlap)):
                chunks.append(DocumentChunkData(content=chunk_text, chunk_index=i))
        except Exception as e:
            chunks.append(DocumentChunkData(content=f"[DOCX error: {e}]", chunk_index=0))
        return ProcessedDocument(document_id=doc_id, workspace_id=ws_id, chunks=chunks)

    def _process_image(self, data: bytes, doc_id: str, ws_id: str, filename: str) -> ProcessedDocument:
        text = ""
        has_ocr = False
        ocr_confidence = None
        try:
            import pytesseract
            from PIL import Image
            img = Image.open(io.BytesIO(data))
            ocr_data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
            text = pytesseract.image_to_string(img)
            confs = [c for c in ocr_data["conf"] if c != -1]
            ocr_confidence = sum(confs) / len(confs) if confs else None
            has_ocr = True
        except Exception as e:
            text = f"[Image OCR failed: {e}]"

        chunks = [DocumentChunkData(content=text or f"[Image: {filename}]", chunk_index=0, content_type="image")]
        return ProcessedDocument(
            document_id=doc_id, workspace_id=ws_id,
            chunks=chunks, has_ocr=has_ocr, ocr_confidence=ocr_confidence,
        )

    def _process_csv(self, data: bytes, doc_id: str, ws_id: str) -> ProcessedDocument:
        chunks = []
        try:
            import pandas as pd
            df = pd.read_csv(io.BytesIO(data))
            # Convert each 20-row batch to a readable text chunk
            for start in range(0, len(df), 20):
                batch = df.iloc[start:start + 20]
                text = batch.to_string(index=False)
                chunks.append(DocumentChunkData(
                    content=text, chunk_index=len(chunks), content_type="table",
                    metadata={"rows": len(batch), "columns": list(df.columns)},
                ))
        except Exception as e:
            chunks.append(DocumentChunkData(content=f"[CSV error: {e}]", chunk_index=0))
        return ProcessedDocument(document_id=doc_id, workspace_id=ws_id, chunks=chunks)

    def _process_xlsx(self, data: bytes, doc_id: str, ws_id: str) -> ProcessedDocument:
        chunks = []
        try:
            import pandas as pd
            xls = pd.ExcelFile(io.BytesIO(data))
            for sheet_name in xls.sheet_names:
                df = xls.parse(sheet_name)
                for start in range(0, len(df), 20):
                    batch = df.iloc[start:start + 20]
                    text = f"Sheet: {sheet_name}\n{batch.to_string(index=False)}"
                    chunks.append(DocumentChunkData(
                        content=text, chunk_index=len(chunks), content_type="table",
                        section_title=sheet_name,
                    ))
        except Exception as e:
            chunks.append(DocumentChunkData(content=f"[XLSX error: {e}]", chunk_index=0))
        return ProcessedDocument(document_id=doc_id, workspace_id=ws_id, chunks=chunks)

    def _process_text(self, data: bytes, doc_id: str, ws_id: str,
                      chunk_size: int, overlap: int) -> ProcessedDocument:
        try:
            text = data.decode("utf-8", errors="replace")
        except Exception:
            text = str(data)
        chunks = [
            DocumentChunkData(content=c, chunk_index=i)
            for i, c in enumerate(self._chunk_text(text, chunk_size, overlap))
        ]
        return ProcessedDocument(document_id=doc_id, workspace_id=ws_id, chunks=chunks)
