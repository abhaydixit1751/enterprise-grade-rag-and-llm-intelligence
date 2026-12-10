# AI Pipeline

## Document Ingestion

### Supported Formats

| Format | Parser | OCR |
|---|---|---|
| PDF | PyMuPDF | Tesseract (scanned pages) |
| DOCX | python-docx | No |
| TXT / MD | UTF-8 decode | No |
| CSV | pandas | No |
| XLSX | openpyxl / pandas | No |
| PNG/JPG/WEBP | Tesseract | Yes |

### Chunking Strategy

Default: **fixed-size character chunking with overlap**

- Chunk size: 512 characters (configurable per KB)
- Overlap: 64 characters
- Each chunk retains: document_id, workspace_id, page_number, section_title, content_type, chunk_index

Planned enhancements: semantic chunking (sentence boundary), parent-child chunking.

### Embedding

- Default model: `BAAI/bge-small-en-v1.5` (384 dimensions, normalized)
- Batch size: 64
- Fallback: deterministic mock embedder (for dev/CI without model weights)
- Results cached by content hash

## Agentic RAG Workflow

### LangGraph Graph

```
query_classifier
  → query_planner
    → query_decomposer
      → query_rewriter
        ├── bm25_retriever
        └── dense_retriever
              → hybrid_merger (RRF)
                → reranker (cross-encoder)
                  → context_compressor (top-5)
                    → evidence_validator
                      ├── [no evidence & iter < 5] → query_rewriter (retry)
                      └── [evidence found] → response_generator
                            → citation_validator
                              → END
```

### Retrieval Strategies

**BM25 (sparse)**: keyword matching, good for exact terms and proper nouns.

**Dense (vector)**: semantic similarity via cosine distance in Qdrant.

**Hybrid (RRF)**: combines both using Reciprocal Rank Fusion:
```
score(d) = Σ 1 / (k + rank_i(d))    k=60
```

**Reranking**: Cross-Encoder `ms-marco-MiniLM-L-6-v2` re-scores top-N candidates for precision.

### Citation Generation

After response generation, the system:
1. Finds `[Source N]` references in the generated text
2. Maps them back to the retrieved chunks
3. Attaches document_id, page_number, and an excerpt to each citation
4. Saves citations to the `message_citations` table

## Evaluation

Configured via RAGAS and DeepEval:

| Metric | Tool | Description |
|---|---|---|
| Faithfulness | RAGAS | Are claims grounded in context? |
| Answer Relevancy | RAGAS | Does the answer address the question? |
| Context Precision | RAGAS | Is retrieved context relevant? |
| Context Recall | RAGAS | Is enough context retrieved? |
| Answer Correctness | RAGAS | Does the answer match the ground truth? |
| Hallucination Rate | DeepEval | Does the answer contain fabricated claims? |

Run an evaluation:
```bash
cd apps/api
python -m scripts.evaluate --kb-id <id> --dataset eval/sample_dataset.json
```
