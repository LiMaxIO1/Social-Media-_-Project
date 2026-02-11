import io

from .utils import register, login, auth_headers


def test_auth_register_login_me(client):
    # register
    email = "u1@example.com"
    password = "User12345!"
    register(client, email, password)

    # login
    token = login(client, email, password)

    # me
    r = client.get("/api/users/me", headers=auth_headers(token))
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["email"] == email


def test_posts_crud_comment_friendship_report(client):
    # Create two users
    u1_email, u1_pwd = "alice@example.com", "Alice12345!"
    u2_email, u2_pwd = "bob@example.com", "Bob12345!"
    register(client, u1_email, u1_pwd)
    register(client, u2_email, u2_pwd)

    t1 = login(client, u1_email, u1_pwd)
    t2 = login(client, u2_email, u2_pwd)

    # Get their ids
    u1 = client.get("/api/users/me", headers=auth_headers(t1)).json()
    u2 = client.get("/api/users/me", headers=auth_headers(t2)).json()

    # --- Create post (with media) as user1 ---
    file_bytes = b"fake-image-bytes"
    files = {"file": ("test.png", io.BytesIO(file_bytes), "image/png")}
    data = {"text": "Hello from Alice"}
    r = client.post("/api/posts", headers=auth_headers(t1), data=data, files=files)
    assert r.status_code == 201, r.text
    post_id = r.json()["post"]["id"]

    # Ensure it is visible in /api/posts and /api/posts/me
    r_all = client.get("/api/posts?limit=30&offset=0", headers=auth_headers(t1))
    assert r_all.status_code == 200, r_all.text
    assert any(p["id"] == post_id for p in r_all.json()["items"])

    r_me = client.get("/api/posts/me?limit=50&offset=0", headers=auth_headers(t1))
    assert r_me.status_code == 200, r_me.text
    assert any(p["id"] == post_id for p in r_me.json()["items"])

    # --- Update post text ---
    r_upd = client.patch(
        f"/api/posts/{post_id}",
        headers=auth_headers(t1),
        data={"text": "Updated text"},
    )
    assert r_upd.status_code == 200, r_upd.text
    assert r_upd.json()["post"]["text"] == "Updated text"

    # --- Comment by user2 (note: API uses query params for simple types) ---
    r_c = client.post(
        f"/api/posts/{post_id}/comments?text=Nice%20post!",
        headers=auth_headers(t2),
    )
    assert r_c.status_code == 200, r_c.text
    comment_id = r_c.json()["comment_id"]

    r_comments = client.get(f"/api/posts/{post_id}/comments?limit=50&offset=0", headers=auth_headers(t1))
    assert r_comments.status_code == 200, r_comments.text
    assert any(c["id"] == comment_id for c in r_comments.json()["items"])

    # --- Friendship: user1 sends request to user2; user2 accepts ---
    r_send = client.post(
        f"/api/friends/requests/send?to_user_id={u2['id']}",
        headers=auth_headers(t1),
    )
    assert r_send.status_code == 200, r_send.text
    req_id = r_send.json()["request_id"]

    incoming = client.get("/api/friends/requests/incoming?limit=50&offset=0", headers=auth_headers(t2))
    assert incoming.status_code == 200, incoming.text
    assert any(rq["id"] == req_id for rq in incoming.json()["items"])

    r_accept = client.post(f"/api/friends/requests/{req_id}/accept", headers=auth_headers(t2))
    assert r_accept.status_code == 200, r_accept.text

    # friends list for user2 must contain user1
    fl = client.get("/api/friends/list?limit=50&offset=0", headers=auth_headers(t2))
    assert fl.status_code == 200, fl.text
    assert any(fr["id"] == u1["id"] for fr in fl.json()["items"])

    # --- Friends feed must include post after friendship (author is friend) ---
    ff = client.get("/api/posts/friends?limit=30&offset=0", headers=auth_headers(t2))
    assert ff.status_code == 200, ff.text
    assert any(p["id"] == post_id for p in ff.json()["items"])

    # --- Report: user2 reports user1 post ---
    rep = client.post(f"/api/moderation/posts/{post_id}/report", headers=auth_headers(t2))
    assert rep.status_code == 201, rep.text

    # Admin can see open reports and resolve
    admin_token = login(client, "admin@example.com", "Admin12345!")
    reports = client.get("/api/moderation/reports/posts?limit=50&offset=0", headers=auth_headers(admin_token))
    assert reports.status_code == 200, reports.text
    items = reports.json()["items"]
    assert any(it["post"]["id"] == post_id for it in items)
    report_id = next(it["id"] for it in items if it["post"]["id"] == post_id)

    res = client.post(f"/api/moderation/reports/posts/{report_id}/resolve", headers=auth_headers(admin_token))
    assert res.status_code == 200, res.text

    reports2 = client.get("/api/moderation/reports/posts?limit=50&offset=0", headers=auth_headers(admin_token))
    assert reports2.status_code == 200, reports2.text
    assert all(it["id"] != report_id for it in reports2.json()["items"])

    # --- Delete comment (by its author) ---
    r_del_c = client.delete(f"/api/posts/comments/{comment_id}", headers=auth_headers(t2))
    assert r_del_c.status_code == 200, r_del_c.text

    # --- Delete post (by author) ---
    r_del = client.delete(f"/api/posts/{post_id}", headers=auth_headers(t1))
    assert r_del.status_code == 200, r_del.text

    # Ensure post is not in list anymore
    r_all2 = client.get("/api/posts?limit=30&offset=0", headers=auth_headers(t1))
    assert r_all2.status_code == 200, r_all2.text
    assert all(p["id"] != post_id for p in r_all2.json()["items"])
