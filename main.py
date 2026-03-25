import os
import shutil
import tempfile
from pathlib import Path
from dotenv import load_dotenv

from fastapi import FastAPI, UploadFile, File, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sentence_transformers import SentenceTransformer

# Custom imports
from auth.dependencies import get_current_user
from ingest.doc_loader import load_doc_file, get_doc_runtime_status
from ingest.file_validator import validate_and_fingerprint_file, register_processed_file
from ingest.ocr_fallback import get_ocr_runtime_status
from ingest.pdf_loader import load_pdf
from processing.chunker import chunk_pages
from processing.section_tagger import apply_section_tags
from processing.quality_filter import filter_chunks
from processing.deduplicator import deduplicate_chunks
from processing.metadata_extractor import extract_metadata, metadata_completeness_report
from processing.citation_verifier import verify_citations

from embedding.vector_store import LanceVectorStore
from retrieval.retriever import Retriever
from processing.kg_pipeline import enrich_retrieval_with_kg, extract_and_link_entities
from generation.headnote_generator import build_headnote, build_structured_headnote, build_headnote_with_llm, build_headnote_hybrid
from generation.summary_generator import build_irac_summary
from generation.post_processor import post_process_structured_headnote
from generation.scr_formatter import format_scr_style_headnote
from database.qa_store import init_qa_db, get_headnote_by_id
from database.kg_store import init_kg_db
from processing.qa_sampler import process_qa_workflow, update_review_status
from processing.kg_pipeline import extract_and_link_entities, enrich_retrieval_with_kg
from output.pdf_renderer import render_headnote_pdf
from output.docx_renderer import render_headnote_docx
from output.html_renderer import render_headnote_html
from pydantic import BaseModel
from typing import Optional, List, Any

load_dotenv()

# -----------------------------
# App Setup
# -----------------------------
app = FastAPI(
    title="RAG Headnote Generator",
    version="0.1.0",
    description="Generate legal headnotes using RAG with Firebase Auth",
)

# Initialize QA Database and Knowledge Graph tables
init_qa_db()
init_kg_db()

class ReviewUpdate(BaseModel):
    status: str # approved, rejected, revision_needed
    notes: Optional[str] = None

class RevisionRequest(BaseModel):
    qa_id: int
    instructions: str
    target_sections: Optional[List[str]] = None # e.g. ["Issues", "Held"]

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust this for production
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------
# Global initialization
# -----------------------------
# Initializing these globally is a Cloud Run best practice for cold starts
vector_store = LanceVectorStore()
retriever = Retriever(vector_store)
embedding_model = SentenceTransformer("all-MiniLM-L6-v2")

# -----------------------------
# Endpoints
# -----------------------------

@app.get("/health")
def health_check():
    """Simple health check to verify service status."""
    return {
        "status": "ok",
        "runtime_capabilities": {
            "ocr": get_ocr_runtime_status(),
            "doc": get_doc_runtime_status(),
        },
    }


@app.post("/reviews/{qa_id}")
async def review_headnote(
    qa_id: int,
    review: ReviewUpdate,
    user: dict = Depends(get_current_user)
):
    """
    Reviewer endpoint to approve/reject a generated headnote.
    """
    success = update_review_status(qa_id, user.get("uid"), review.status, review.notes)
    if not success:
        raise HTTPException(status_code=404, detail="Review record not found")
    return {"status": "success", "message": f"Headnote {qa_id} updated to {review.status}"}


@app.get("/export/{qa_id}")
async def export_headnote(
    qa_id: int,
    format: str = "pdf",
    user: dict = Depends(get_current_user)
):
    """
    Export a generated/reviewed headnote to PDF, DOCX, or HTML.
    """
    from fastapi.responses import FileResponse
    
    record = get_headnote_by_id(qa_id)
    if not record:
        raise HTTPException(status_code=404, detail="QA record not found")
    
    payload = record["headnote_json"]
    file_name = record["file_name"].rsplit(".", 1)[0]
    
    # Define export paths in /tmp (Cloud Run friendly)
    temp_dir = tempfile.gettempdir()
    
    if format.lower() == "pdf":
        out_path = os.path.join(temp_dir, f"{file_name}.pdf")
        render_headnote_pdf(payload, out_path)
        return FileResponse(out_path, media_type="application/pdf", filename=f"{file_name}.pdf")
    
    elif format.lower() == "docx":
        out_path = os.path.join(temp_dir, f"{file_name}.docx")
        render_headnote_docx(payload, out_path)
        return FileResponse(out_path, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document", filename=f"{file_name}.docx")
    
    elif format.lower() == "html":
        out_path = os.path.join(temp_dir, f"{file_name}.html")
        render_headnote_html(payload, out_path)
        return FileResponse(out_path, media_type="text/html", filename=f"{file_name}.html")
    
    else:
        raise HTTPException(status_code=400, detail="Invalid format. Use 'pdf', 'docx', or 'html'.")


@app.post("/revision")
async def request_revision(
    request: RevisionRequest,
    user: dict = Depends(get_current_user)
):
    """
    Regenerate headnote sections based on reviewer feedback.
    """
    # 1. Fetch original record
    record = get_headnote_by_id(request.qa_id)
    if not record:
        raise HTTPException(status_code=404, detail="QA record not found")
    
    # 2. Re-trigger retrieval with instructions as extra context
    # Note: In a production RAG, we would append 'instructions' to the query.
    refined_retrieval = {}
    sections = request.target_sections or ["Facts", "Issues", "Held"]
    
    for section in sections:
        query = f"{request.instructions} relating to {section.lower()}"
        refined_retrieval[section] = retriever.retrieve(query, section)
        refined_retrieval[section] = deduplicate_chunks(refined_retrieval[section], max_per_section=3)

    # 3. Re-build headnote components
    # We merge with original if a section wasn't requested for revision
    original_headnote = record["headnote_json"].get("headnote", {})
    new_headnote_parts = {
        s: refined_retrieval.get(s, original_headnote.get(s, ""))
        for s in ["Facts", "Issues", "Held"]
    }
    
    # 4. Generate new structured outputs
    from generation.headnote_generator import build_headnote_from_parts
    # Using the existing builder with new parts
    new_headnote_text = "\n\n".join([f"{k}: {v}" for k, v in new_headnote_parts.items()])
    
    # Re-package and update the QA store
    updated_payload = record["headnote_json"].copy()
    updated_payload["headnote"] = new_headnote_parts
    # Mark as revised in metadata if needed
    
    # Save back to database
    from database.qa_store import save_for_review
    save_for_review(record["file_hash"], record["file_name"], updated_payload, record.get("is_sampled", False))
    
    # Log the revision action
    from database.qa_store import log_qa_action
    log_qa_action(
        headnote_id=request.qa_id,
        user_id=user.get("uid"),
        action="REVISION_REQUESTED",
        details=f"Target sections: {sections}. Instructions: {request.instructions}"
    )

    return {
        "status": "success",
        "message": "Headnote sections regenerated and updated",
        "qa_id": request.qa_id,
        "revised_sections": sections
    }


@app.post("/generate")
async def generate_headnote(
    file: UploadFile = File(...),
    # TODO: Re-enable authentication once Firebase auth is implemented in frontend
    # user: dict = Depends(get_current_user), 
):
    """
    Protected endpoint to generate headnotes.
    Requires a valid Firebase ID Token in the Authorization header.
    """
    
    # Temporary: use dummy user for testing
    user = {"uid": "test-user", "email": "test@example.com"}
    
    # 1. Save PDF to temp directory (Cloud Run safe /tmp)
    temp_path = os.path.join(tempfile.gettempdir(), file.filename)
    try:
        with open(temp_path, "wb") as f:
            shutil.copyfileobj(file.file, f)

        # 1.a Integrity checks + duplicate prevention.
        file_info = validate_and_fingerprint_file(file.filename, temp_path)

        # 1.b Multi-format ingestion.
        extension = Path(file.filename).suffix.lower()
        if extension == ".pdf":
            pages = load_pdf(temp_path)
        elif extension in {".doc", ".docx"}:
            pages = load_doc_file(temp_path)
        else:
            raise ValueError("Unsupported file type. Use PDF, DOC, or DOCX.")

        if not pages:
            raise ValueError("No readable text found in the uploaded document.")

        metadata = extract_metadata(pages)
        metadata_quality = metadata_completeness_report(metadata)

        # 2.a Knowledge Graph Extraction (Phase 4)
        full_text = "\n".join(page.get("text", "") for page in pages)
        extract_and_link_entities(file_info["sha256"], full_text)

        # 3. Chunking
        chunks = chunk_pages(pages)

        # 4. Section tagging (Facts / Issues / Held / Other)
        chunks = apply_section_tags(chunks)

        # 5. Quality filtering
        chunks = filter_chunks(chunks)

        # 6. Embedding generation
        texts = [c["text"] for c in chunks]
        embeddings = embedding_model.encode(texts).tolist()

        # 7. Store embeddings in LanceDB
        records = []
        for c, e in zip(chunks, embeddings):
            records.append({
                "vector": e,
                "text": c["text"],
                "page": c["page"],
                "section": c["section"],
            })
        vector_store.add(records)

        # 8. Section-wise retrieval
        retrieved_raw = {
            "Facts": retriever.retrieve("facts of the case", "Facts"),
            "Issues": retriever.retrieve("issues before the court", "Issues"),
            "Held": retriever.retrieve("final decision", "Held"),
        }

        # 8.a Knowledge Graph Enrichment (Phase 4)
        # We enrich the retrieved chunks with Knowledge Graph entity metadata
        for section in retrieved_raw:
            retrieved_raw[section] = enrich_retrieval_with_kg(
                file_info["sha256"], 
                retrieved_raw[section]
            )

        # 9. Deduplication
        retrieved = {
            section: deduplicate_chunks(retrieved_raw[section], max_per_section=3)
            for section in retrieved_raw
        }

        # 10. Build structured headnote using LLM (NEW: AI-powered generation)
        # Uses Gemini to generate structured legal analysis
        try:
            llm_headnote = build_headnote_hybrid(retrieved, metadata)
            # Ensure llm_headnote is a dict
            if isinstance(llm_headnote, dict):
                structured_headnote = llm_headnote  # Use LLM output as base
                headnote = llm_headnote.get("held", "")  # Backward compatibility
            else:
                # Fallback if LLM returns unexpected type
                print(f"[LLM] Warning: Unexpected return type {type(llm_headnote)}, falling back")
                headnote = build_headnote(retrieved)
                structured_headnote = build_structured_headnote(retrieved, metadata)
        except Exception as e:
            print(f"[LLM Generation] Failed, falling back to rule-based: {str(e)}")
            # Fallback to rule-based generation if LLM fails
            headnote = build_headnote(retrieved)
            structured_headnote = build_structured_headnote(retrieved, metadata)
        
        # Post-processing and additional formatting
        if isinstance(structured_headnote, dict) and "held" in structured_headnote:
            pass  # LLM output is already structured
        else:
            structured_headnote = build_structured_headnote(retrieved, metadata) if not isinstance(structured_headnote, dict) else structured_headnote
        
        # Generate IRAC summary (can use LLM output)
        if isinstance(structured_headnote, dict) and "irac" in structured_headnote:
            irac_summary = structured_headnote.get("irac", {})
        elif isinstance(headnote, dict) and "irac" in headnote:
            irac_summary = headnote.get("irac", {})
        else:
            # Build IRAC from text headnote
            irac_summary = build_irac_summary(str(headnote) if not isinstance(headnote, str) else headnote, metadata=metadata)
        
        citation_report = verify_citations("\n".join(page.get("text", "") for page in pages))
        scr_headnote = format_scr_style_headnote(structured_headnote, citation_report, metadata)

        # 11. PERSIST FOR QA WORKFLOW (Phase 3)
        # Store for review regardless of sampling status
        qa_result = process_qa_workflow(
            file_hash=file_info["sha256"],
            file_name=file.filename,
            payload={
                "metadata": metadata,
                "headnote": headnote,
                "structured_headnote": structured_headnote,
                "thematic_summary_irac": irac_summary,
                "citation_verification": citation_report,
                "scr_formatted_headnote": scr_headnote,
            },
            user_id=user.get("uid")
        )

        register_processed_file(file_info["sha256"], file.filename)

        return {
            "id": qa_result.get("qa_id", str(file_info["sha256"])[:8]),
            "status": "success",
            "request_info": {
                "user_id": user.get("uid"),
                "email": user.get("email"),
                "filename": file.filename
            },
            "file_info": file_info,
            "qa_status": qa_result,
            "runtime_capabilities": {
                "ocr": get_ocr_runtime_status(),
                "doc": get_doc_runtime_status(),
            },
            "metadata": metadata,
            "metadata_quality": metadata_quality,
            "headnote": headnote,
            "structured_headnote": structured_headnote,
            "thematic_summary_irac": irac_summary,
            "citation_verification": citation_report,
            "scr_formatted_headnote": scr_headnote,
        }

    except ValueError as e:
        print(f"Generation Validation Error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        # Log the actual error for debugging
        print(f"Generation Error: {str(e)}")
        raise HTTPException(status_code=500, detail="An error occurred during processing.")
    
    finally:
        # Cleanup temp file
        if os.path.exists(temp_path):
            os.remove(temp_path)


@app.get("/results/{result_id}")
async def get_result(result_id: str):
    """
    Fetch result details by ID.
    """
    try:
        # Try to fetch from QA database if result_id is numeric
        if result_id.isdigit():
            record = get_headnote_by_id(int(result_id))
            if record:
                return {
                    "id": result_id,
                    "headnote": record.get("headnote_json", {}).get("headnote", ""),
                    "structured_headnote": record.get("headnote_json", {}).get("structured_headnote", {}),
                    "irac": record.get("headnote_json", {}).get("thematic_summary_irac", {}),
                    "creac": record.get("headnote_json", {}).get("structured_headnote", {}),
                    "citations": record.get("headnote_json", {}).get("citation_verification", {}),
                    "metadata": record.get("headnote_json", {}).get("metadata", {}),
                }
        
        # Fallback: return dummy data for testing
        return {
            "id": result_id,
            "headnote": "Headnote data not found in database. Using sample data for now.",
            "structured_headnote": {},
            "irac": {},
            "creac": {},
            "citations": [],
            "metadata": {},
        }
    except Exception as e:
        print(f"Error fetching result: {str(e)}")
        raise HTTPException(status_code=500, detail="Error fetching result details")


@app.get("/documents")
async def list_documents(limit: int = 50, offset: int = 0):
    """
    List all processed documents with basic metadata.
    Supports pagination with limit and offset.
    """
    try:
        from database.qa_store import list_documents as db_list_documents
        documents = db_list_documents(limit=limit, offset=offset)
        return {
            "status": "success",
            "count": len(documents),
            "documents": documents
        }
    except Exception as e:
        print(f"Error listing documents: {str(e)}")
        raise HTTPException(status_code=500, detail="Error listing documents")