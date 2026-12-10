import pytest

from auth_shared import Claims, Role

from bff_fakes import FakeImport
from bff_service.services.scope_service import Scope, ScopeResolver


def ids(response) -> list[int]:
    return [item["student_id"] for item in response.json()["items"]]


def claims(role: Role, group_ids=(), faculty_ids=()) -> Claims:
    return Claims(user_id=1, role=role, group_ids=list(group_ids), faculty_ids=list(faculty_ids), session_id=1)


@pytest.mark.parametrize("scope,requested,narrowed", [
    (Scope(None), None, None),
    (Scope(None), [20, 10, 10], [10, 20]),
    (Scope(frozenset({10, 11})), None, [10, 11]),
    (Scope(frozenset({10, 11})), [11, 20], [11]),
    (Scope(frozenset({10})), [20], []),
])
def test_scope_narrows_requested_groups_to_allowed_ones(scope, requested, narrowed):
    assert scope.narrow(requested) == narrowed


@pytest.mark.parametrize("user_claims,group_ids", [
    (claims(Role.admin), None),
    (claims(Role.curator, group_ids=[10]), frozenset({10})),
    (claims(Role.dean, faculty_ids=[1]), frozenset({10, 11})),
    (claims(Role.dean), frozenset()),
    (claims(Role.curator), frozenset()),
])
def test_scope_follows_the_role(user_claims, group_ids):
    assert ScopeResolver(FakeImport()).resolve(user_claims).group_ids == group_ids


def test_admin_sees_everyone_most_urgent_first(client, as_user):
    response = client.get("/students", headers=as_user(Role.admin))

    assert response.status_code == 200
    assert ids(response) == [1, 4, 3, 2]
    assert [i["attention"] for i in response.json()["items"]] == ["urgent", "urgent", "watch", "ok"]
    assert response.json()["run"]["id"] == 5
    assert response.json()["total"] == 4


def test_curator_sees_only_their_groups(client, as_user, fakes):
    response = client.get("/students", headers=as_user(Role.curator, group_ids=[10]))

    assert ids(response) == [1, 2]
    assert fakes.insights.calls[0] == ("current", [10], 500, 0)


def test_curator_asking_for_someone_elses_group_gets_nothing(client, as_user, fakes):
    response = client.get("/students", params={"group_ids": [20]}, headers=as_user(Role.curator, group_ids=[10]))

    assert response.json() == {"run": None, "total": 0, "items": []}
    assert fakes.insights.calls == []


def test_dean_sees_their_faculty(client, as_user):
    response = client.get("/students", headers=as_user(Role.dean, faculty_ids=[1]))

    assert ids(response) == [1, 3, 2]


def test_list_items_carry_names_groups_and_risk_levels(client, as_user):
    [first, *_] = client.get("/students", headers=as_user(Role.admin)).json()["items"]

    assert (first["full_name"], first["group_name"], first["last_contact_on"]) == ("Ivan Petrenko", "CS-10", None)
    assert {"risk_type": "exam_admission_denial", "level": "high"} in first["risks"]


@pytest.mark.parametrize("params,expected", [
    ({"risk_type": "exam_admission_denial"}, [1]),
    ({"risk_type": "academic_debt"}, [4]),
    ({"attention": "watch"}, [3]),
    ({"category": "medium"}, [4, 3]),
    ({"search": "IVAN"}, [1]),
    ({"worsened_only": True}, [1, 4]),
    ({"group_ids": [11, 20]}, [4, 3]),
])
def test_filters(client, as_user, params, expected):
    assert ids(client.get("/students", params=params, headers=as_user(Role.admin))) == expected


def test_paging_keeps_the_attention_order(client, as_user):
    response = client.get("/students", params={"limit": 2, "offset": 1}, headers=as_user(Role.admin))

    assert ids(response) == [4, 3]
    assert response.json()["total"] == 4


def test_viewing_the_list_is_audited_with_the_students_shown(client, as_user, fakes):
    client.get("/students", params={"limit": 2}, headers=as_user(Role.curator, group_ids=[10]))

    assert fakes.auth.events == [{
        "action": "student_list_viewed", "target_type": None, "target_id": None,
        "details": {"group_ids": [10], "student_ids": [1, 2]},
    }]


def test_no_data_is_returned_when_the_audit_cannot_be_written(client, as_user, fakes):
    fakes.auth.audit_down = True

    response = client.get("/students", headers=as_user(Role.admin))

    assert response.status_code == 503
    assert "items" not in response.json()


def test_card_of_a_student_in_scope(client, as_user, fakes):
    response = client.get("/students/1", headers=as_user(Role.curator, group_ids=[10]))

    assert response.status_code == 200
    card = response.json()
    assert card["student"] == {
        "id": 1, "full_name": "Ivan Petrenko", "email": "ivan@pnu.edu.ua",
        "study_mode": "full_time", "group_id": 10, "group_name": "CS-10",
    }
    assert card["insight"]["run_id"] == 5
    assert [c["direction"] for c in card["changes"]] == ["worsened"]
    assert card["contacts"] == []
    assert fakes.auth.events[-1] == {
        "action": "student_insight_viewed", "target_type": "student", "target_id": 1,
        "details": {"insight_run_id": 5},
    }


@pytest.mark.parametrize("user", [
    {"role": Role.curator, "group_ids": [10]},
    {"role": Role.dean, "faculty_ids": [1]},
])
def test_a_student_outside_the_scope_does_not_exist_for_the_viewer(client, as_user, fakes, user):
    response = client.get("/students/4", headers=as_user(**user))

    assert response.status_code == 404
    assert fakes.auth.events == []


def test_unknown_student_is_404(client, as_user):
    assert client.get("/students/999", headers=as_user(Role.admin)).status_code == 404


def test_everything_needs_a_token(client):
    for path in ("/students", "/students/1", "/changes", "/groups", "/groups/summaries"):
        assert client.get(path).status_code in (401, 403)
