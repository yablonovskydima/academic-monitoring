import httpx
import pytest

import bff_service.clients.base_client as base_client
from bff_service.clients.base_client import DownstreamError, ServiceUnavailable
from bff_service.clients.insights_service_client import InsightsServiceClient
from bff_service.clients.ml_service_client import MlServiceClient


class FakeRequest:
    def __init__(self, *outcomes):
        self.outcomes = list(outcomes)
        self.calls = []

    def __call__(self, method, url, params=None, json=None, headers=None, timeout=None):
        self.calls.append({"method": method, "url": url, "params": params, "json": json, "headers": headers})
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        status, body = outcome
        return httpx.Response(status, json=body, request=httpx.Request(method, url))


@pytest.fixture()
def fake(monkeypatch):
    def _install(*outcomes) -> FakeRequest:
        request = FakeRequest(*outcomes)
        monkeypatch.setattr(base_client.httpx, "request", request)
        return request
    return _install


def test_json_comes_back_as_is(fake):
    request = fake((200, {"id": 3}))

    assert MlServiceClient("http://ml.test/").get_job("training", 3) == {"id": 3}
    assert request.calls[0]["url"] == "http://ml.test/training/jobs/3"


def test_a_network_error_is_service_unavailable(fake):
    fake(httpx.ConnectError("refused"))

    with pytest.raises(ServiceUnavailable, match="ml-service is unavailable"):
        MlServiceClient("http://ml.test").get_model_versions()


def test_a_server_error_is_service_unavailable(fake):
    fake((503, {"detail": "down"}))

    with pytest.raises(ServiceUnavailable):
        MlServiceClient("http://ml.test").get_model_versions()


def test_a_client_error_keeps_the_downstream_status_and_detail(fake):
    fake((409, {"detail": {"message": "A training job is already running"}}))

    with pytest.raises(DownstreamError) as error:
        MlServiceClient("http://ml.test").start_job("training", requested_by=7)

    assert error.value.status_code == 409
    assert error.value.detail == {"message": "A training job is already running"}


def test_not_found_lookups_return_none(fake):
    fake((404, {"detail": "nope"}))

    assert MlServiceClient("http://ml.test").get_latest_job("inference") is None


def test_list_filters_are_sent_only_when_given(fake):
    request = fake((200, {"items": []}), (200, {"items": []}))
    client = InsightsServiceClient("http://insights.test")

    client.get_current_students(group_ids=[1, 2], limit=10)
    client.get_current_students()

    assert request.calls[0]["params"] == {"limit": 10, "offset": 0, "group_ids": [1, 2]}
    assert request.calls[1]["params"] == {"limit": 50, "offset": 0}


def test_health_is_false_instead_of_raising(fake):
    fake(httpx.ConnectError("refused"), (200, {"status": "ok"}))
    client = MlServiceClient("http://ml.test")

    assert client.health() is False
    assert client.health() is True
