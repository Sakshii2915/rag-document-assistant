import pytest


def test_conversation_lifecycle(client):
    # 1. Create conversation
    create_res = client.post("/api/conversations", json={"title": "AI Research Discussion"})
    assert create_res.status_code == 201
    conv = create_res.json()
    conv_id = conv["id"]
    assert conv["title"] == "AI Research Discussion"

    # 2. List conversations
    list_res = client.get("/api/conversations")
    assert list_res.status_code == 200
    assert any(c["id"] == conv_id for c in list_res.json())

    # 3. Get messages (initially empty)
    msg_res = client.get(f"/api/conversations/{conv_id}/messages")
    assert msg_res.status_code == 200
    assert len(msg_res.json()) == 0

    # 4. Delete conversation
    del_res = client.delete(f"/api/conversations/{conv_id}")
    assert del_res.status_code == 200
    assert client.get(f"/api/conversations/{conv_id}/messages").status_code == 404


def test_chat_ask_with_citations(client, sample_pdf_path):
    # First upload document
    with open(sample_pdf_path, "rb") as f:
        up_res = client.post(
            "/api/documents/upload",
            files={"file": ("clinical_ai.pdf", f, "application/pdf")}
        )
    assert up_res.status_code == 201
    doc_id = up_res.json()["document"]["id"]

    # Ask a question without conversation_id (should auto-create)
    ask_res = client.post(
        "/api/chat/ask",
        json={
            "question": "What is the sensitivity percentage of machine learning algorithms in detecting diabetic retinopathy?",
            "similarity_threshold": 0.0,
            "top_k": 3
        }
    )
    assert ask_res.status_code == 200
    data = ask_res.json()
    assert "conversation_id" in data
    assert "answer" in data
    assert "sources" in data
    assert len(data["sources"]) > 0

    # Verify citation attributes
    first_citation = data["sources"][0]
    assert first_citation["document_name"] == "clinical_ai.pdf"
    assert first_citation["page_number"] in [1, 2]
    assert "excerpt" in first_citation
    assert "similarity_score" in first_citation

    conv_id = data["conversation_id"]

    # Verify messages in conversation
    msgs = client.get(f"/api/conversations/{conv_id}/messages").json()
    assert len(msgs) == 2
    assert msgs[0]["role"] == "user"
    assert msgs[1]["role"] == "assistant"

    # Ask a follow-up question in the same conversation
    followup_res = client.post(
        "/api/chat/ask",
        json={
            "conversation_id": conv_id,
            "question": "What regulatory guidelines must be followed?",
            "similarity_threshold": 0.0,
            "top_k": 3
        }
    )
    assert followup_res.status_code == 200
    assert followup_res.json()["conversation_id"] == conv_id

    # Messages now should be 4
    updated_msgs = client.get(f"/api/conversations/{conv_id}/messages").json()
    assert len(updated_msgs) == 4
