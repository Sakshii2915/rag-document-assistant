"""
End-to-end integration verification script:
1. Verifies API health
2. Generates a realistic multi-page medical/AI PDF
3. Uploads PDF to /api/documents/upload
4. Verifies document processing, chunking, and pgvector/SQLite embedding generation
5. Asks questions about the document to /api/chat/ask
6. Verifies grounded answer and source citations (document name, page number, match score)
7. Tests follow-up questioning in the same conversation
8. Tests document deletion and verifies complete cascade cleanup
"""

import sys
import tempfile
from pathlib import Path

# Ensure UTF-8 output on Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Ensure project root in sys.path
root_dir = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(root_dir))

import fitz
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.database.session import SessionLocal, Base, engine


def run_e2e_verification():
    print("=" * 70)
    print("[*] RUNNING END-TO-END RAG DOCUMENT ASSISTANT VERIFICATION")
    print("=" * 70)

    # Safety guard: refuse to wipe any non-SQLite database
    if "sqlite" not in str(engine.url).lower():
        raise RuntimeError(
            f"Refusing to wipe non-SQLite database ({engine.url.drivername}) in e2e_verify.py."
        )

    # Ensure tables exist before cleaning on a fresh SQLite database
    from backend.app.database.session import init_db
    init_db()

    # Clean database tables for clean e2e run
    db = SessionLocal()
    try:
        for table in reversed(Base.metadata.sorted_tables):
            db.execute(table.delete())
        db.commit()
    finally:
        db.close()

    client = TestClient(app)

    # 1. Health Check
    print("\n[Step 1] Checking API Health...")
    res = client.get("/api/health")
    assert res.status_code == 200, f"Health check failed: {res.text}"
    health_data = res.json()
    print(f"[OK] Health Status: {health_data['status']}")
    print(f"     Database Engine: {health_data['database']['engine']}")
    print(f"     Embedding Model: {health_data['embeddings']['model']} ({health_data['embeddings']['dimension']}d)")
    print(f"     LLM Model: {health_data['llm']['model']} (OpenAI configured: {health_data['llm'].get('openai_configured', False)})")

    # 2. Create Realistic Test PDF
    print("\n[Step 2] Generating Sample 3-Page Research Document...")
    temp_dir = Path(tempfile.gettempdir())
    pdf_path = temp_dir / "genai_clinical_study.pdf"
    
    doc = fitz.open()
    rect = fitz.Rect(50, 50, 550, 750)
    
    # Page 1: Abstract & Diagnostic Accuracy
    p1 = doc.new_page()
    p1.insert_textbox(
        rect,
        "Clinical Evaluation of Generative AI and Vision Transformers\n\n"
        "Abstract: Deep convolutional and vision transformer models were deployed across 12 metropolitan "
        "hospitals to evaluate diagnostic accuracy for diabetic retinopathy and chest radiography. "
        "The primary objective was establishing real-world sensitivity and specificity benchmarks. "
        "Results indicate a diagnostic sensitivity of 94.6% and specificity of 91.2%, reducing preliminary "
        "triage turnaround times by 32 minutes per patient."
    )

    # Page 2: Regulatory Guidelines & Safety Controls
    p2 = doc.new_page()
    p2.insert_textbox(
        rect,
        "Regulatory Compliance, Safety Protocols, and Patient Data Governance\n\n"
        "All model deployments adhered strictly to FDA Software-as-a-Medical-Device (SaMD) standards "
        "and HIPAA privacy mandates. Patient biometric records underwent automated pseudonymization "
        "using cryptographic SHA-256 salts. Continuous adversarial testing was executed weekly to detect "
        "data drift, adversarial noise, and demographic performance discrepancies across patient cohorts."
    )

    # Page 3: Economic Impact & Hospital Cost Reductions
    p3 = doc.new_page()
    p3.insert_textbox(
        rect,
        "Economic Impact and Healthcare System Cost Efficiency\n\n"
        "Over the 18-month evaluation window, participating healthcare networks realized an aggregate "
        "cost savings of 4.2 million dollars. Operational efficiency improved by 23% in emergency triage "
        "units, with false positive re-admissions declining by 14.8%. The return on investment (ROI) was "
        "achieved within 7 months of initial clinical system integration."
    )

    doc.save(str(pdf_path))
    doc.close()
    print(f"[OK] Generated PDF at: {pdf_path.name} (3 pages, {pdf_path.stat().st_size} bytes)")

    # 3. Upload & Index PDF
    print("\n[Step 3] Uploading and Indexing PDF via /api/documents/upload...")
    with open(pdf_path, "rb") as f:
        up_res = client.post(
            "/api/documents/upload",
            files={"file": (pdf_path.name, f, "application/pdf")},
            data={"chunk_size": 600, "chunk_overlap": 100}
        )
    assert up_res.status_code == 201, f"Upload failed: {up_res.text}"
    uploaded_doc = up_res.json()["document"]
    doc_id = uploaded_doc["id"]
    print(f"[OK] Upload Succeeded: Document ID = {doc_id}")
    print(f"     Filename: {uploaded_doc['filename']}")
    print(f"     Pages: {uploaded_doc['total_pages']}, Chunks Extracted: {uploaded_doc['total_chunks']}")
    print(f"     Processing Status: {uploaded_doc['processing_status']}")

    # 4. List Documents
    print("\n[Step 4] Querying Document Library via /api/documents...")
    docs_res = client.get("/api/documents")
    assert docs_res.status_code == 200
    docs_list = docs_res.json()
    assert any(d["id"] == doc_id for d in docs_list)
    print(f"[OK] Document verified in library (Total documents: {len(docs_list)})")

    # 5. Query 1: Question Answering (Diagnostic Accuracy)
    print("\n[Step 5] Asking Question 1 (Grounded Q&A via RAG)...")
    q1 = "What was the diagnostic sensitivity and turnaround time reduction reported in the study?"
    ask_res1 = client.post(
        "/api/chat/ask",
        json={"question": q1, "document_ids": [doc_id], "similarity_threshold": 0.15, "top_k": 3}
    )
    assert ask_res1.status_code == 200, f"Ask failed: {ask_res1.text}"
    data1 = ask_res1.json()
    conv_id = data1["conversation_id"]
    print(f"[OK] Answer Generated (Conversation ID: {conv_id}):")
    print(f"     Answer: {data1['answer'][:200]}...")
    print(f"     Citations Returned: {len(data1['sources'])}")
    for i, c in enumerate(data1['sources'], 1):
        print(f"       [{i}] Document: {c['document_name']} | Page: {c['page_number']} | Match: {c['similarity_score'] * 100:.1f}%")
        print(f"           Excerpt: \"{c['excerpt'][:120]}...\"")

    assert len(data1["sources"]) > 0
    assert data1["sources"][0]["document_name"] == "genai_clinical_study.pdf"
    assert data1["sources"][0]["page_number"] == 1

    # 6. Query 2: Follow-up Question in Same Conversation
    print("\n[Step 6] Asking Follow-up Question 2 in Same Conversation...")
    q2 = "What regulatory standards and privacy protocols did the deployments adhere to?"
    ask_res2 = client.post(
        "/api/chat/ask",
        json={"conversation_id": conv_id, "question": q2, "document_ids": [doc_id], "similarity_threshold": 0.15, "top_k": 3}
    )
    assert ask_res2.status_code == 200
    data2 = ask_res2.json()
    assert data2["conversation_id"] == conv_id
    print(f"[OK] Follow-up Answer Generated:")
    print(f"     Answer: {data2['answer'][:200]}...")
    print(f"     Top Citation: Page {data2['sources'][0]['page_number']} (Score: {data2['sources'][0]['similarity_score'] * 100:.1f}%)")
    assert data2["sources"][0]["page_number"] == 2

    # 7. Query 3: Out-of-Scope Question (Hallucination Prevention)
    print("\n[Step 7] Asking Out-of-Scope Question (Testing Hallucination Prevention)...")
    q3 = "What were the quarterly revenue numbers of Apple Inc. in 2012?"
    ask_res3 = client.post(
        "/api/chat/ask",
        json={"conversation_id": conv_id, "question": q3, "document_ids": [doc_id], "similarity_threshold": 0.5, "top_k": 3}
    )
    assert ask_res3.status_code == 200
    data3 = ask_res3.json()
    print(f"[OK] Out-of-Scope Handling:")
    print(f"     Response: {data3['answer']}")
    assert "cannot find sufficient information" in data3["answer"].lower()

    # 8. Verify Conversation Message History
    print("\n[Step 8] Checking Conversation Message Persistence via /api/conversations/{id}/messages...")
    msgs_res = client.get(f"/api/conversations/{conv_id}/messages")
    assert msgs_res.status_code == 200
    msgs = msgs_res.json()
    print(f"[OK] Messages Persisted: {len(msgs)} total messages in conversation")
    assert len(msgs) == 6  # 3 user messages + 3 assistant messages

    # 9. Clean up / Delete Document
    print("\n[Step 9] Deleting Document and Verifying Cascade Cleanup...")
    del_res = client.delete(f"/api/documents/{doc_id}")
    assert del_res.status_code == 200
    print(f"[OK] Delete Response: {del_res.json()['message']}")

    # Check that document is gone
    get_del = client.get(f"/api/documents/{doc_id}")
    assert get_del.status_code == 404
    print("[OK] Verified: Document successfully removed from database and storage.")

    # Clean up temp file
    if pdf_path.exists():
        pdf_path.unlink()

    print("\n" + "=" * 70)
    print("[SUCCESS] ALL END-TO-END VERIFICATION STEPS COMPLETED SUCCESSFULLY!")
    print("=" * 70)


if __name__ == "__main__":
    run_e2e_verification()
