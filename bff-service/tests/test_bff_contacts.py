from datetime import date, timedelta

import pytest

from auth_shared import Role

CONTACT = {"contacted_on": "2026-11-10", "channel": "meeting", "summary": "Talked about the missed labs"}


def add(client, headers, student_id=1, **overrides):
    return client.post(f"/students/{student_id}/contacts", json={**CONTACT, **overrides}, headers=headers)


def test_curator_records_a_contact_with_their_student(client, as_user, fakes):
    response = add(client, as_user(Role.curator, user_id=7, group_ids=[10]), follow_up_on="2026-11-24")

    assert response.status_code == 201
    contact = response.json()
    assert (contact["student_id"], contact["group_id"], contact["author_user_id"]) == (1, 10, 7)
    assert contact["author_name"] == "Olena Curatorenko"
    assert contact["follow_up_on"] == "2026-11-24"
    assert fakes.auth.events[-1]["action"] == "student_contact_added"


def test_the_contact_shows_up_in_the_card_and_the_list(client, as_user):
    headers = as_user(Role.curator, group_ids=[10])
    add(client, headers)

    card = client.get("/students/1", headers=headers).json()
    listed = {i["student_id"]: i for i in client.get("/students", headers=headers).json()["items"]}

    assert [c["summary"] for c in card["contacts"]] == ["Talked about the missed labs"]
    assert listed[1]["last_contact_on"] == "2026-11-10"
    assert listed[2]["last_contact_on"] is None


def test_contacts_are_listed_newest_first(client, as_user):
    headers = as_user(Role.curator, group_ids=[10])
    add(client, headers, contacted_on="2026-11-01", summary="first")
    add(client, headers, contacted_on="2026-11-12", summary="second")

    assert [c["summary"] for c in client.get("/students/1/contacts", headers=headers).json()] == ["second", "first"]


@pytest.mark.parametrize("role,extra", [(Role.dean, {"faculty_ids": [1]}), (Role.admin, {})])
def test_only_curators_record_contacts(client, as_user, role, extra):
    response = add(client, as_user(role, **extra))

    assert response.status_code == 403


def test_dean_reads_contacts_of_their_faculty(client, as_user):
    add(client, as_user(Role.curator, group_ids=[10]))

    response = client.get("/students/1/contacts", headers=as_user(Role.dean, faculty_ids=[1]))

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_curator_cannot_touch_a_student_outside_their_groups(client, as_user):
    headers = as_user(Role.curator, group_ids=[10])

    assert add(client, headers, student_id=4).status_code == 404
    assert client.get("/students/4/contacts", headers=headers).status_code == 404


@pytest.mark.parametrize("overrides", [
    {"contacted_on": (date.today() + timedelta(days=1)).isoformat()},
    {"follow_up_on": "2026-11-01"},
    {"summary": ""},
    {"channel": "pigeon"},
])
def test_invalid_contacts_are_rejected(client, as_user, overrides):
    assert add(client, as_user(Role.curator, group_ids=[10]), **overrides).status_code == 422


def test_a_contact_is_not_kept_when_the_audit_fails(client, as_user, fakes):
    headers = as_user(Role.curator, group_ids=[10])
    fakes.auth.audit_down = True

    assert add(client, headers).status_code == 503

    fakes.auth.audit_down = False
    assert client.get("/students/1/contacts", headers=headers).json() == []


def test_the_author_deletes_their_contact(client, as_user, fakes):
    headers = as_user(Role.curator, user_id=7, group_ids=[10])
    contact_id = add(client, headers).json()["id"]

    assert client.delete(f"/contacts/{contact_id}", headers=headers).status_code == 204
    assert client.get("/students/1/contacts", headers=headers).json() == []
    assert fakes.auth.events[-1]["action"] == "student_contact_deleted"


def test_nobody_else_deletes_a_contact(client, as_user):
    contact_id = add(client, as_user(Role.curator, user_id=7, group_ids=[10])).json()["id"]

    assert client.delete(f"/contacts/{contact_id}", headers=as_user(Role.curator, user_id=8, group_ids=[10])).status_code == 403
    assert client.delete(f"/contacts/{contact_id}", headers=as_user(Role.admin, user_id=1)).status_code == 403
    assert client.delete("/contacts/999", headers=as_user(Role.curator, user_id=7)).status_code == 404
