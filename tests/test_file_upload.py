import io
import docx

def test_markdown_file_import(client):
    md_content = b"# Q4 Objectives\n\n- Ship Ajaia Docs\n- Improve team velocity"
    files = {"file": ("q4_goals.md", md_content, "text/markdown")}
    
    res = client.post("/api/uploads/import", files=files, data={"create_document": "true"}, headers={"x-user-id": "user_sarah"})
    assert res.status_code == 200
    data = res.json()
    assert "document_id" in data
    assert "Q4 Objectives" in data["title"]
    assert "<h1>Q4 Objectives</h1>" in data["html"]
    assert "<li>Ship Ajaia Docs</li>" in data["html"]

def test_docx_file_import(client):
    doc = docx.Document()
    doc.add_heading("Design Guidelines", level=1)
    doc.add_paragraph("Clean typography and spacing rules.")
    
    bio = io.BytesIO()
    doc.save(bio)
    bio.seek(0)

    files = {"file": ("guidelines.docx", bio.read(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}
    res = client.post("/api/uploads/import", files=files, data={"create_document": "true"}, headers={"x-user-id": "user_elena"})
    assert res.status_code == 200
    data = res.json()
    assert "document_id" in data
    assert "Design Guidelines" in data["html"]

def test_attachment_upload_and_download(client):
    doc_res = client.post("/api/documents", json={"title": "Doc with attachments"}, headers={"x-user-id": "user_alex"})
    doc_id = doc_res.json()["id"]

    file_data = b"Sample attachment binary content"
    files = {"file": ("diagram.png", file_data, "image/png")}
    upload_res = client.post(f"/api/documents/{doc_id}/attachments", files=files, headers={"x-user-id": "user_alex"})
    assert upload_res.status_code == 200
    attach = upload_res.json()
    attach_id = attach["id"]

    list_res = client.get(f"/api/documents/{doc_id}/attachments", headers={"x-user-id": "user_alex"})
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1

    dl_res = client.get(f"/api/attachments/{attach_id}/download")
    assert dl_res.status_code == 200
    assert dl_res.content == file_data