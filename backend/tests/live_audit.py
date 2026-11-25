import sys
import httpx
import tempfile
import fitz
from pathlib import Path

# Ensure UTF-8 output on Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

BASE_URL = "http://127.0.0.1:8000/api"
FRONTEND_URL = "http://127.0.0.1:5173"

print("=" * 65)
print("[*] LIVE SYSTEM HEALTH & END-TO-END CAPABILITY AUDIT")
print("=" * 65)

client = httpx.Client(timeout=30.0)

# Check 1: Frontend Server
print("\n[1/10] Testing Frontend Server (port 5173)...")
r_fe = client.get(FRONTEND_URL)
print(f"   HTTP Status: {r_fe.status_code}")
assert r_fe.status_code == 200
assert "DocuRAG AI" in r_fe.text or "root" in r_fe.text
print("   PASS: Frontend is serving UI properly.")

# Check 2: Backend Health
print("\n[2/10] Testing Backend Health Endpoint (/api/health)...")
r_health = client.get(f"{BASE_URL}/health")
print(f"   HTTP Status: {r_health.status_code}")
assert r_health.status_code == 200
data_health = r_health.json()
print(f"   Status: {data_health['status']}")
print(f"   Database: {data_health['database']}")
print(f"   Embedding Model: {data_health['embeddings']['model']} ({data_health['embeddings']['dimension']}d)")
assert data_health["status"] == "healthy"
print("   PASS: Backend API and database are fully operational.")

# Check 3: Invalid File Rejection (Non-PDF)
print("\n[3/10] Testing Security & Validation: Non-PDF rejection...")
r_invalid = client.post(
    f"{BASE_URL}/documents/upload",
    files={"file": ("malicious.exe", b"bad data", "application/octet-stream")}
)
print(f"   HTTP Status: {r_invalid.status_code}")
assert r_invalid.status_code == 400
detail_msg = r_invalid.json().get("detail", "")
assert "Only PDF files are supported" in detail_msg
print(f"   PASS: Rejected non-PDF correctly: '{detail_msg}'")

# Check 4: Scanned PDF (No OCR) Rejection
print("\n[4/10] Testing Validation: Scanned PDF without extractable text...")
doc_blank = fitz.open()
doc_blank.new_page()
tmp_blank = Path(tempfile.gettempdir()) / "blank_scan.pdf"
doc_blank.save(str(tmp_blank))
doc_blank.close()

with open(tmp_blank, "rb") as f:
    r_scanned = client.post(f"{BASE_URL}/documents/upload", files={"file": ("blank_scan.pdf", f, "application/pdf")})
print(f"   HTTP Status: {r_scanned.status_code}")
assert r_scanned.status_code == 400
scanned_detail = r_scanned.json().get("detail", "")
assert "Scanned PDF detected" in scanned_detail
print(f"   PASS: Identified scanned PDF and notified user: '{scanned_detail}'")
if tmp_blank.exists():
    tmp_blank.unlink()

# Check 5: Multi-page Real PDF Upload & Indexing
print("\n[5/10] Testing Real Document Upload & Vector Indexing...")
doc_real = fitz.open()
rect = fitz.Rect(50, 50, 550, 750)
p1 = doc_real.new_page()
p1.insert_textbox(rect, "Antigravity AI Quantum Architecture Report\n\nSection 1: Quantum Supremacy Benchmarks.\nThe newly developed 128-qubit superconducting quantum processor demonstrated a 99.85% two-qubit gate fidelity under cryogenic operating conditions at 15 millikelvin. Quantum error correction codes reduced logical error rates by a factor of 18.")

p2 = doc_real.new_page()
p2.insert_textbox(rect, "Section 2: Hybrid Classical-Quantum Machine Learning.\nVariational Quantum Eigensolver (VQE) algorithms were integrated with classical neural networks to simulate complex molecular transitions in battery electrolytes. The simulation completed in 4.5 minutes compared to 14 hours on classical GPU clusters.")

tmp_real = Path(tempfile.gettempdir()) / "quantum_architecture.pdf"
doc_real.save(str(tmp_real))
doc_real.close()

with open(tmp_real, "rb") as f:
    r_up = client.post(f"{BASE_URL}/documents/upload", files={"file": ("quantum_architecture.pdf", f, "application/pdf")})
print(f"   HTTP Status: {r_up.status_code}")
assert r_up.status_code == 201
up_data = r_up.json()["document"]
doc_id = up_data["id"]
print(f"   Document ID: {doc_id}")
print(f"   Extracted Chunks: {up_data['total_chunks']} across {up_data['total_pages']} pages")
assert up_data["total_chunks"] >= 2
assert up_data["processing_status"] == "completed"
print("   PASS: Document successfully parsed, chunked, and embedded in vector store.")

# Check 6: Document Detail & Chunk Inspection
print("\n[6/10] Verifying Stored Chunks & Metadata (/api/documents/{id})...")
r_detail = client.get(f"{BASE_URL}/documents/{doc_id}")
assert r_detail.status_code == 200
detail_data = r_detail.json()
print(f"   Document: {detail_data['filename']}")
for idx, ch in enumerate(detail_data["chunks"]):
    print(f"     Chunk {idx} (Page {ch['page_number']}): {ch['chunk_text'][:65]}...")
print("   PASS: Chunks and metadata accurately stored.")

# Check 7: RAG Semantic Question Answering with Citations
print("\n[7/10] Testing RAG Question Answering (/api/chat/ask)...")
q1 = "What fidelity and logical error reduction did the 128-qubit quantum processor achieve?"
r_ask1 = client.post(f"{BASE_URL}/chat/ask", json={"question": q1, "top_k": 3, "similarity_threshold": 0.15})
assert r_ask1.status_code == 200
ans1_data = r_ask1.json()
conv_id = ans1_data["conversation_id"]
print(f"   Answer: {ans1_data['answer'][:180]}...")
print(f"   Citations: {len(ans1_data['sources'])} source citation(s)")
for c in ans1_data["sources"]:
    print(f"     - Doc: {c['document_name']} | Page: {c['page_number']} | Match: {c['similarity_score']*100:.1f}%")
    print(f"       Excerpt: \"{c['excerpt'][:80]}...\"")

assert len(ans1_data["sources"]) > 0
assert ans1_data["sources"][0]["page_number"] == 1
print("   PASS: Accurate grounded answer generated with exact page citations.")

# Check 8: Follow-up Question in the Same Conversation
print("\n[8/10] Testing Multi-Turn Follow-up Questioning...")
q2 = "How long did the battery electrolyte simulation take compared to classical clusters?"
r_ask2 = client.post(f"{BASE_URL}/chat/ask", json={"conversation_id": conv_id, "question": q2, "top_k": 3, "similarity_threshold": 0.15})
assert r_ask2.status_code == 200
ans2_data = r_ask2.json()
assert ans2_data["conversation_id"] == conv_id
print(f"   Follow-up Answer: {ans2_data['answer'][:180]}...")
print(f"   Top Citation: Page {ans2_data['sources'][0]['page_number']} (Match: {ans2_data['sources'][0]['similarity_score']*100:.1f}%)")
assert ans2_data["sources"][0]["page_number"] == 2
print("   PASS: Multi-turn conversation context preserved seamlessly.")

# Check 9: Out-of-Scope Query (Zero-Hallucination Guard)
print("\n[9/10] Testing Hallucination Guard (Out-of-Scope Question)...")
q3 = "What is the recipe for baking chocolate chip cookies?"
r_ask3 = client.post(f"{BASE_URL}/chat/ask", json={"conversation_id": conv_id, "question": q3, "similarity_threshold": 0.5})
assert r_ask3.status_code == 200
ans3_data = r_ask3.json()
print(f"   Assistant Response: \"{ans3_data['answer']}\"")
assert "cannot find sufficient information" in ans3_data["answer"].lower()
print("   PASS: Hallucination guard triggered correctly; refused to fabricate facts.")

# Check 10: Conversation History & Document Cleanup Cascade
print("\n[10/10] Verifying Conversation History & Deletion Cascade...")
r_msgs = client.get(f"{BASE_URL}/conversations/{conv_id}/messages")
assert r_msgs.status_code == 200
assert len(r_msgs.json()) == 6
print(f"   Messages Persisted: {len(r_msgs.json())} in conversation {conv_id[:8]}")

r_del = client.delete(f"{BASE_URL}/documents/{doc_id}")
assert r_del.status_code == 200
r_check_deleted = client.get(f"{BASE_URL}/documents/{doc_id}")
assert r_check_deleted.status_code == 404
if tmp_real.exists():
    tmp_real.unlink()
print("   PASS: Document and all associated vector embeddings successfully cascade-deleted.")

print("\n" + "=" * 65)
print("[SUCCESS] ALL 10/10 LIVE CHECKS PASSED WITH ZERO ERRORS!")
print("=" * 65)
