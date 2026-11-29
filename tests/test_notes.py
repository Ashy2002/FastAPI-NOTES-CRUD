from tests.conftest import register_and_login


def make(client, headers, title="Groceries", content="milk, eggs", tags=None):
    r = client.post("/notes", json={"title": title, "content": content, "tags": tags or []}, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()


def test_crud_lifecycle(client, auth_headers):
    note = make(client, auth_headers, tags=["Home", " home ", "errands"])
    assert note["tags"] == ["errands", "home"]  # normalized + deduplicated
    assert note["is_done"] is False

    r = client.patch(f"/notes/{note['id']}", json={"is_done": True, "tags": ["done"]}, headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["is_done"] is True
    assert r.json()["tags"] == ["done"]
    assert r.json()["title"] == "Groceries"  # untouched by partial update

    assert client.get(f"/notes/{note['id']}", headers=auth_headers).status_code == 200
    assert client.delete(f"/notes/{note['id']}", headers=auth_headers).status_code == 204
    assert client.get(f"/notes/{note['id']}", headers=auth_headers).status_code == 404


def test_users_cannot_see_each_others_notes(client, auth_headers):
    note = make(client, auth_headers)
    other = register_and_login(client, email="other@example.com")

    assert client.get("/notes", headers=other).json()["total"] == 0
    assert client.get(f"/notes/{note['id']}", headers=other).status_code == 404
    assert client.patch(f"/notes/{note['id']}", json={"title": "hacked"}, headers=other).status_code == 404
    assert client.delete(f"/notes/{note['id']}", headers=other).status_code == 404


def test_filter_search_tag_and_paginate(client, auth_headers):
    make(client, auth_headers, title="Python tips", content="use venv", tags=["code"])
    make(client, auth_headers, title="Groceries", content="buy PYTHON book", tags=["home"])
    done = make(client, auth_headers, title="Gym", content="legs", tags=["health"])
    client.patch(f"/notes/{done['id']}", json={"is_done": True}, headers=auth_headers)

    def titles(**params):
        return [n["title"] for n in client.get("/notes", params=params, headers=auth_headers).json()["items"]]

    assert sorted(titles(q="python")) == ["Groceries", "Python tips"]  # case-insensitive, title or content
    assert titles(tag="code") == ["Python tips"]
    assert titles(is_done=True) == ["Gym"]

    page = client.get("/notes", params={"limit": 2, "offset": 0}, headers=auth_headers).json()
    assert page["total"] == 3 and len(page["items"]) == 2
    page2 = client.get("/notes", params={"limit": 2, "offset": 2}, headers=auth_headers).json()
    assert len(page2["items"]) == 1


def test_validation(client, auth_headers):
    assert client.post("/notes", json={"title": "", "content": "x"}, headers=auth_headers).status_code == 422
    assert client.get("/notes", params={"limit": 1000}, headers=auth_headers).status_code == 422


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}
