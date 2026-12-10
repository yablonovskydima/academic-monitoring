import pytest

from auth_service.models.curator_group_assignment import CuratorGroupAssignment
from auth_service.models.user import UserRoleEnum
from helpers import auth_headers, login, make_user


def headers_for(client, db_session, role: UserRoleEnum, email: str) -> dict:
    make_user(db_session, role, email)
    return auth_headers(login(client, email)["access_token"])


def test_a_user_records_an_event_about_their_own_action(client, db_session):
    curator = make_user(db_session, UserRoleEnum.curator, "viewer@example.com")
    headers = auth_headers(login(client, "viewer@example.com")["access_token"])

    response = client.post("/audit-log/events", headers=headers, json={
        "action": "student_insight_viewed", "target_type": "student", "target_id": 15, "details": {"run_id": 3},
    })

    assert response.status_code == 201
    entry = response.json()
    assert (entry["user_id"], entry["action"], entry["target_type"], entry["target_id"]) == (
        curator.id, "student_insight_viewed", "student", 15,
    )


def test_the_actor_comes_from_the_token_not_the_body(client, db_session):
    headers = headers_for(client, db_session, UserRoleEnum.curator, "honest@example.com")

    response = client.post("/audit-log/events", headers=headers, json={
        "action": "student_list_viewed", "user_id": 999,
    })

    assert response.status_code == 201
    assert response.json()["user_id"] != 999


def test_only_allowlisted_actions_can_be_recorded(client, db_session):
    headers = headers_for(client, db_session, UserRoleEnum.admin, "forger@example.com")

    response = client.post("/audit-log/events", headers=headers, json={"action": "user_role_changed"})

    assert response.status_code == 422


def test_recording_an_event_needs_a_token(client):
    assert client.post("/audit-log/events", json={"action": "student_list_viewed"}).status_code in (401, 403)


@pytest.fixture()
def assignments(db_session):
    active = make_user(db_session, UserRoleEnum.curator, "active.curator@example.com")
    gone = make_user(db_session, UserRoleEnum.curator, "gone.curator@example.com")
    gone.is_active = False
    db_session.add_all([
        CuratorGroupAssignment(user_id=active.id, group_id=10),
        CuratorGroupAssignment(user_id=gone.id, group_id=20),
        CuratorGroupAssignment(user_id=active.id, group_id=30),
    ])
    db_session.commit()
    return active, gone


@pytest.mark.parametrize("role", [UserRoleEnum.admin, UserRoleEnum.dean])
def test_admin_and_dean_see_who_curates_which_group(client, db_session, assignments, role):
    active, gone = assignments
    headers = headers_for(client, db_session, role, f"{role.value}.reader@example.com")

    response = client.get("/curator-assignments/", headers=headers, params={"group_ids": [10, 20]})

    assert response.status_code == 200
    assert [(c["group_id"], c["user_id"], c["is_active"]) for c in response.json()] == [
        (10, active.id, True), (20, gone.id, False),
    ]
    assert response.json()[0]["first_name"] == "Test"


def test_without_a_filter_every_assignment_is_listed(client, db_session, assignments):
    headers = headers_for(client, db_session, UserRoleEnum.admin, "all.reader@example.com")

    assert [c["group_id"] for c in client.get("/curator-assignments/", headers=headers).json()] == [10, 20, 30]


def test_curators_cannot_list_other_curators(client, db_session, assignments):
    headers = headers_for(client, db_session, UserRoleEnum.curator, "nosy@example.com")

    assert client.get("/curator-assignments/", headers=headers).status_code == 403
