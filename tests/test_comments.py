def test_comments_and_threading(client):
    doc_res = client.post("/api/documents", json={"title": "Review Document"}, headers={"x-user-id": "user_alex"})
    doc_id = doc_res.json()["id"]

    client.post(f"/api/documents/{doc_id}/shares", json={"user_id": "user_sarah", "role": "editor"}, headers={"x-user-id": "user_alex"})

    comment_res = client.post(f"/api/documents/{doc_id}/comments", json={
        "selected_text": "Review Document",
        "comment_text": "Please check section 2"
    }, headers={"x-user-id": "user_alex"})
    assert comment_res.status_code == 200
    parent_comment = comment_res.json()
    parent_id = parent_comment["id"]

    reply_res = client.post(f"/api/documents/{doc_id}/comments", json={
        "parent_id": parent_id,
        "comment_text": "Section 2 looks good to me!"
    }, headers={"x-user-id": "user_sarah"})
    assert reply_res.status_code == 200

    get_comments = client.get(f"/api/documents/{doc_id}/comments", headers={"x-user-id": "user_alex"})
    assert get_comments.status_code == 200
    threads = get_comments.json()
    assert len(threads) == 1
    assert len(threads[0]["replies"]) == 1
    assert threads[0]["replies"][0]["comment_text"] == "Section 2 looks good to me!"

    resolve_res = client.put(f"/api/documents/{doc_id}/comments/{parent_id}/resolve?resolved=true", headers={"x-user-id": "user_alex"})
    assert resolve_res.status_code == 200