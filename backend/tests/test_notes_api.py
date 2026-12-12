"""Tests for study notes and external reference links API."""

from fastapi.testclient import TestClient


def _register(client: TestClient, email: str) -> dict[str, str]:
    res = client.post(
        "/api/auth/register",
        json={"email": email, "password": "password123", "display_name": "Note Tester"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_notes_crud_links_and_search(client: TestClient) -> None:
    headers = _register(client, "notes@example.com")

    empty = client.get("/api/notes", headers=headers)
    assert empty.status_code == 200
    assert empty.json() == []

    created = client.post(
        "/api/notes",
        headers=headers,
        json={
            "title": "React rendering deep dive",
            "content": "Memoize expensive trees only after profiling with DevTools.",
            "skill_name": "React.js",
            "links": [
                {"title": "React docs", "url": "https://react.dev/reference/react/memo"},
                {"title": "", "url": "https://web.dev/articles/optimize-inp"},
            ],
        },
    )
    assert created.status_code == 201
    note = created.json()
    assert note["title"] == "React rendering deep dive"
    assert note["skill_name"] == "React.js"
    assert len(note["links"]) == 2
    assert note["links"][1]["title"] == "web.dev"

    listed = client.get("/api/notes", params={"q": "devtools"}, headers=headers)
    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()] == [note["id"]]

    by_link = client.get("/api/notes", params={"q": "react.dev"}, headers=headers)
    assert by_link.status_code == 200
    assert [item["id"] for item in by_link.json()] == [note["id"]]

    no_match = client.get("/api/notes", params={"q": "kubernetes"}, headers=headers)
    assert no_match.status_code == 200
    assert no_match.json() == []

    updated = client.patch(
        f"/api/notes/{note['id']}",
        headers=headers,
        json={
            "title": "React performance notes",
            "content": "Profile first, then optimize renders.",
            "skill_name": "React.js",
            "links": [{"title": "React profiler", "url": "https://react.dev/reference/react/Profiler"}],
        },
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "React performance notes"
    assert len(updated.json()["links"]) == 1

    deleted = client.delete(f"/api/notes/{note['id']}", headers=headers)
    assert deleted.status_code == 204
    assert client.get("/api/notes", headers=headers).json() == []


def test_notes_reject_unsafe_links_and_isolate_accounts(client: TestClient) -> None:
    first = _register(client, "notes-a@example.com")
    second = _register(client, "notes-b@example.com")

    bad = client.post(
        "/api/notes",
        headers=first,
        json={
            "title": "Bad link",
            "content": "",
            "links": [{"title": "XSS", "url": "javascript:alert(1)"}],
        },
    )
    assert bad.status_code == 422

    bad_domain = client.post(
        "/api/notes",
        headers=first,
        json={
            "title": "Bad domain",
            "content": "",
            "links": [{"title": "Invalid", "url": "https://notadomain"}],
        },
    )
    assert bad_domain.status_code == 422

    created = client.post(
        "/api/notes",
        headers=first,
        json={"title": "Private study note", "content": "Only for first account."},
    )
    assert created.status_code == 201
    note_id = created.json()["id"]

    assert client.get("/api/notes", headers=second).json() == []
    assert (
        client.patch(
            f"/api/notes/{note_id}",
            headers=second,
            json={"title": "Stolen", "content": ""},
        ).status_code
        == 404
    )
    assert client.delete(f"/api/notes/{note_id}", headers=second).status_code == 404
