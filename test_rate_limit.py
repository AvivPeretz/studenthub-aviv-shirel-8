# test_rate_limit.py - tests for @rate_limit (STU-802)
#
# Time comes from a fake clock, so the tests move it forward and never sleep.
import logging

import pytest
from flask import Flask

from data import COURSES_DB, STUDENTS_DB
from decorators import rate_limit
from repositories import InMemoryCourseRepository, InMemoryStudentRepository
from server import create_app


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


@pytest.fixture
def clock():
    return FakeClock()


# ---------- the decorator alone, on a tiny app ----------
@pytest.fixture
def app(clock):
    app = Flask(__name__)
    app.calls = 0                               # how many times the view really ran

    @app.post("/hit")
    @rate_limit(3, 10, clock)                   # 3 requests in 10 seconds
    def hit():
        app.calls += 1
        return {"ok": True}

    return app


def hit(app, ip="10.0.0.1"):
    return app.test_client().post("/hit", environ_base={"REMOTE_ADDR": ip})


def test_requests_up_to_the_limit_pass(app):
    assert [hit(app).status_code for _ in range(3)] == [200, 200, 200]


def test_request_over_the_limit_gets_429_and_the_view_does_not_run(app):
    for _ in range(3):
        hit(app)
    response = hit(app)
    assert response.status_code == 429
    assert "error" in response.get_json()
    assert response.headers["Retry-After"] == "10"
    assert app.calls == 3


def test_retry_after_is_rounded_up_to_whole_seconds(app, clock):
    for _ in range(3):
        hit(app)
    clock.advance(2.5)                          # 7.5 seconds left
    assert hit(app).headers["Retry-After"] == "8"


def test_client_can_send_again_after_retry_after(app, clock):
    for _ in range(3):
        hit(app)
    clock.advance(int(hit(app).headers["Retry-After"]))
    assert hit(app).status_code == 200


def test_window_is_sliding(app, clock):
    hit(app)                                    # second 0
    clock.advance(6)
    hit(app)                                    # second 6
    hit(app)
    clock.advance(4)                            # second 10: only the first request is out
    assert hit(app).status_code == 200
    assert hit(app).status_code == 429


def test_blocked_requests_are_not_counted(app, clock):
    for _ in range(6):                          # 3 pass, 3 are blocked
        hit(app)
        clock.advance(1)
    clock.advance(4)                            # second 10: the first request is out
    assert hit(app).status_code == 200


def test_each_client_is_counted_alone(app):
    for _ in range(4):
        hit(app, "10.0.0.1")
    assert hit(app, "10.0.0.1").status_code == 429
    assert hit(app, "10.0.0.7").status_code == 200


# ---------- the real route, through create_app ----------
CART_ITEMS = "/api/v1/students/1/cart/items"


@pytest.fixture
def client(clock):
    app = create_app(InMemoryCourseRepository(COURSES_DB), InMemoryStudentRepository(STUDENTS_DB), clock=clock)
    return app.test_client()


def test_sixth_add_to_cart_in_a_minute_gets_429(client, clock):
    for _ in range(5):
        assert client.post(CART_ITEMS, json={"course_id": "101"}).status_code in (201, 409)
    blocked = client.post(CART_ITEMS, json={"course_id": "202"})
    assert blocked.status_code == 429
    assert blocked.headers["Retry-After"] == "60"
    assert client.get("/api/v1/students/1/cart").get_json()["count"] == 1     # 202 was not added

    clock.advance(60)
    assert client.post(CART_ITEMS, json={"course_id": "202"}).status_code == 201


def test_get_is_not_limited(client):
    for _ in range(6):
        client.post(CART_ITEMS, json={"course_id": "101"})
    assert [client.get("/api/v1/students/1/cart").status_code for _ in range(10)] == [200] * 10


def test_bad_body_is_counted_too(client):
    for _ in range(5):
        assert client.post(CART_ITEMS, data="oops").status_code == 400
    assert client.post(CART_ITEMS, json={"course_id": "101"}).status_code == 429


def test_blocked_request_is_written_to_the_log(client, caplog):
    with caplog.at_level(logging.INFO, logger="studenthub"):
        for _ in range(6):
            client.post(CART_ITEMS, json={"course_id": "101"})
    assert f"POST {CART_ITEMS} -> 429" in caplog.text
