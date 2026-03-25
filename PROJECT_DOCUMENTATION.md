# RAG Headnote Generator Documentation

## Overview
This project is a FastAPI-based service for generating legal headnotes from PDF documents using Retrieval-Augmented Generation (RAG) and Firebase authentication. It processes legal documents, extracts and chunks text, tags sections, filters for quality, embeds text, stores and retrieves relevant information, and finally generates structured headnotes.

---

## Main Workflow

1. **Authentication**
   - Uses Firebase for user authentication.
   - The endpoint `/generate` is protected and requires a valid Firebase ID Token in the Authorization header.
   - Token verification is handled in `auth/firebase.py` and `auth/dependencies.py`.

2. **PDF Ingestion**
   - Uploaded PDF is saved to a temporary directory.
   - `ingest/pdf_loader.py` extracts page-wise text from the PDF.

3. **Chunking**
   - Text from each page is split into chunks of configurable size (`CHUNK_SIZE` from `config/settings.py`).
   - Implemented in `processing/chunker.py`.

4. **Section Tagging**
   - Each chunk is tagged as "Facts", "Issues", "Held", or "Other" based on its content.
   - Logic is in `processing/section_tagger.py`.

5. **Quality Filtering**
   - Chunks with fewer than a minimum number of words (`MIN_CHUNK_WORDS`) are filtered out.
   - See `processing/quality_filter.py`.

6. **Embedding Generation**
   - Uses SentenceTransformer (model: `all-MiniLM-L6-v2`) to generate embeddings for each chunk.

7. **Vector Store**
   - Embeddings and metadata are stored in LanceDB (`embedding/vector_store.py`).
   - LanceDB is used for efficient vector search and retrieval.

8. **Retrieval**
   - For each section (Facts, Issues, Held), relevant chunks are retrieved using semantic search (`retrieval/retriever.py`).
   - Retrieval uses the embedding model and LanceDB.

9. **Deduplication**
   - Retrieved chunks are deduplicated to ensure diversity and avoid repetition (`processing/deduplicator.py`).

10. **Headnote Generation**
    - Structured headnotes are built from the retrieved and deduplicated chunks (`generation/headnote_generator.py`).
    - Output is organized by section and includes page references.

11. **Output**
    - The result is returned as a JSON object containing the headnote and request info.
    - Errors are handled gracefully, and temporary files are cleaned up after processing.

---

## Key Files & Modules
- `main.py`: FastAPI app, endpoint definitions, workflow orchestration.
- `auth/`: Firebase authentication logic.
- `ingest/`: PDF loading and text extraction.
- `processing/`: Chunking, section tagging, quality filtering, deduplication.
- `embedding/`: Vector store management (LanceDB).
- `retrieval/`: Semantic search and retrieval logic.
- `generation/`: Headnote construction.
- `config/settings.py`: Configuration constants (model, chunk size, etc).

---

## Data Flow Diagram

1. **User uploads PDF** →
2. **PDF text extracted** →
3. **Text chunked** →
4. **Chunks tagged by section** →
5. **Quality filtered** →
6. **Embeddings generated** →
7. **Embeddings stored in LanceDB** →
8. **Relevant chunks retrieved by section** →
9. **Chunks deduplicated** →
10. **Headnote generated and returned**

---

## Configuration
- All main parameters (embedding model, chunk size, etc.) are set in `config/settings.py`.
- CORS is enabled for all origins (adjust for production).
- Temporary files are stored in OS temp directory and cleaned up after processing.

---

## Error Handling
- Errors during processing are logged and returned as HTTP 500 responses.
- Invalid authentication returns HTTP 401.

---

## Extensibility
- Modular design allows for easy extension (e.g., new section tags, different embedding models, alternative vector stores).
- Add new endpoints or processing steps as needed.

---

## Usage
- Start the FastAPI server and POST a PDF to `/generate` with a valid Firebase token.
- The service returns a structured headnote JSON.

---

## Authors & License
- See `README.md` for authorship and licensing details.
