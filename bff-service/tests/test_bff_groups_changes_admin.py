import pytest

from auth_shared import Role


def test_curator_sees_their_groups_without_curator_details(client, as_user):
    groups = client.get("/groups", headers=as_user(Role.curator, group_ids=[10])).json()

    assert [(g["id"], g["name"], g["curators"], g["has_active_curator"]) for g in groups] == [
        (10, "CS-10", None, None),
    ]


def test_dean_sees_faculty_groups_and_which_lack_an_active_curator(client, as_user):
    groups = {g["id"]: g for g in client.get("/groups", headers=as_user(Role.dean, faculty_ids=[1])).json()}

    assert set(groups) == {10, 11}
    assert groups[10]["has_active_curator"] is True
    assert groups[11]["has_active_curator"] is False
    assert groups[11]["curators"][0]["last_name"] == "D"


def test_admin_sees_every_group(client, as_user):
    groups = client.get("/groups", headers=as_user(Role.admin)).json()

    assert [g["id"] for g in groups] == [10, 11, 20]
    assert groups[2]["has_active_curator"] is False


def test_group_summaries_are_limited_to_the_scope_and_named(client, as_user, fakes):
    response = client.get("/groups/summaries", headers=as_user(Role.dean, faculty_ids=[1]))

    assert [(s["group_id"], s["group_name"]) for s in response.json()["items"]] == [(10, "CS-10"), (11, "CS-11")]
    assert fakes.insights.calls == [("summaries", [10, 11])]
    assert fakes.auth.events[-1] == {
        "action": "group_summaries_viewed", "target_type": None, "target_id": None, "details": {"group_ids": [10, 11]},
    }


def test_changes_default_to_the_worsened_ones_of_the_scope(client, as_user, fakes):
    response = client.get("/changes", headers=as_user(Role.curator, group_ids=[10]))

    assert fakes.insights.calls == [("changes", [10], True)]
    [change] = response.json()["items"]
    assert (change["student_id"], change["full_name"], change["group_name"]) == (1, "Ivan Petrenko", "CS-10")
    assert fakes.auth.events[-1]["action"] == "insight_changes_viewed"


def test_all_changes_on_request(client, as_user):
    response = client.get("/changes", params={"worsened_only": False}, headers=as_user(Role.admin))

    assert [c["student_id"] for c in response.json()["items"]] == [1, 2, 4]


def test_admin_manages_users_through_the_bff(client, as_user, fakes):
    headers = as_user(Role.admin)

    listed = client.get("/admin/auth/users", params={"limit": 10}, headers=headers)
    patched = client.patch("/admin/auth/users/5", json={"first_name": "New"}, headers=headers)
    deleted = client.delete("/admin/auth/users/5", headers=headers)

    assert listed.json() == {"path": "/users/"}
    assert patched.status_code == 200
    assert deleted.status_code == 204
    assert fakes.auth.forwarded == [
        ("GET", "/users/", {"limit": "10"}, None),
        ("PATCH", "/users/5", {}, {"first_name": "New"}),
        ("DELETE", "/users/5", {}, None),
    ]


def test_auth_service_errors_reach_the_admin_unchanged(client, as_user):
    response = client.get("/admin/auth/users/999", headers=as_user(Role.admin))

    assert response.status_code == 404
    assert response.json() == {"detail": "User not found"}


@pytest.mark.parametrize("path", ["auth/introspect", "users/../auth/introspect", "", "health"])
def test_only_admin_resources_are_forwarded(client, as_user, fakes, path):
    assert client.get(f"/admin/auth/{path}", headers=as_user(Role.admin)).status_code == 404
    assert fakes.auth.forwarded == []


@pytest.mark.parametrize("role", [Role.curator, Role.dean])
def test_admin_area_is_closed_to_others(client, as_user, fakes, role):
    assert client.get("/admin/auth/users", headers=as_user(role)).status_code == 403
    assert client.post("/ml/training/jobs", headers=as_user(role)).status_code == 403
    assert fakes.auth.forwarded == []
    assert fakes.ml.started == []


def test_starting_a_job_is_audited_with_the_job_id(client, as_user, fakes):
    response = client.post("/ml/inference/jobs", headers=as_user(Role.admin, user_id=42))

    assert response.status_code == 202
    assert fakes.ml.started == [("inference", 42)]
    assert fakes.auth.events[-1] == {
        "action": "ml_job_started", "target_type": "ml_job", "target_id": 31, "details": {"job_type": "inference"},
    }


def test_a_running_job_conflict_is_passed_through(client, as_user):
    headers = as_user(Role.admin)
    client.post("/ml/training/jobs", headers=headers)

    response = client.post("/ml/training/jobs", headers=headers)

    assert response.status_code == 409
    assert response.json() == {"detail": {"message": "already running"}}


def test_services_health(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/health/services").json() == {
        "auth-service": "ok", "import-service": "ok", "ml-service": "unavailable", "insights-service": "ok",
    }


def test_login_and_wrong_password_pass_through(client):
    assert client.post("/auth/login", json={"login": "a", "password": "right"}).json()["access_token"] == "a"

    wrong = client.post("/auth/login", json={"login": "a", "password": "wrong"})

    assert (wrong.status_code, wrong.json()) == (401, {"detail": "Invalid login or password"})
