def test_list_documents(client):
    res = client.get("/api/documents", headers={"x-user-id": "user_alex"})
    assert res.status_code == 200
    docs = res.json()
    assert len(docs) >= 1
    assert any(d["title"].startswith("🚀 Product Requirements") for d in docs)

def test_filter_and_search_documents(client):
    owned_res = client.get("/api/documents?filter=owned", headers={"x-user-id": "user_alex"})
    assert owned_res.status_code == 200
    for doc in owned_res.json():
        assert doc["user_role"] == "owner"

    search_res = client.get("/api/documents?search=Design", headers={"x-user-id": "user_alex"})
    assert search_res.status_code == 200
    assert len(search_res.json()) >= 1

def test_create_and_update_document(client):
    create_res = client.post("/api/documents", json={
        "title": "Architecture Blueprint",
        "content_html": "<p>Initial content</p>",
        "template": "spec"
    }, headers={"x-user-id": "user_alex"})
    
    assert create_res.status_code == 201
    doc = create_res.json()
    doc_id = doc["id"]
    assert doc["user_role"] == "owner"
    assert "Project Specification" in doc["title"]

    update_res = client.put(f"/api/documents/{doc_id}", json={
        "title": "Ajaia Architecture Spec v2",
        "content_html": "<h1>Updated Architecture</h1><p>New details</p>",
        "create_version": True,
        "version_note": "v2 snapshot"
    }, headers={"x-user-id": "user_alex"})
    
    assert update_res.status_code == 200
    updated = update_res.json()
    assert updated["title"] == "Ajaia Architecture Spec v2"
    assert "Updated Architecture" in updated["content_html"]

    ver_res = client.get(f"/api/documents/{doc_id}/versions", headers={"x-user-id": "user_alex"})
    assert ver_res.status_code == 200
    versions = ver_res.json()
    assert len(versions) >= 2

    v_id = versions[-1]["id"]
    restore_res = client.post(f"/api/documents/{doc_id}/versions/restore", json={"version_id": v_id}, headers={"x-user-id": "user_alex"})
    assert restore_res.status_code == 200

    exp_md = client.get(f"/api/documents/{doc_id}/export/md", headers={"x-user-id": "user_alex"})
    assert exp_md.status_code == 200
    assert "Project Specification" in exp_md.text

    exp_html = client.get(f"/api/documents/{doc_id}/export/html", headers={"x-user-id": "user_alex"})
    assert exp_html.status_code == 200
    assert "<h1>" in exp_html.text

    exp_txt = client.get(f"/api/documents/{doc_id}/export/txt", headers={"x-user-id": "user_alex"})
    assert exp_txt.status_code == 200
    assert len(exp_txt.text) > 0

    del_res = client.delete(f"/api/documents/{doc_id}", headers={"x-user-id": "user_alex"})
    assert del_res.status_code == 200