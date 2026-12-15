# test_decorators.py - בודקים את ה-Decorators לבד, על אפליקציית Flask זעירה
#
# ה-Decorators לא יודעים כלום על קורסים או עגלות. לכן גם הבדיקה שלהם לא צריכה את StudentHub:
# בונים אפליקציה קטנה עם נתיב מזויף, ועוטפים אותו.
import logging

import pytest
from flask import Flask, jsonify, request

from decorators import log_request, require_json


@pytest.fixture
def app():
    app = Flask(__name__)
    app.calls = []                              # כמה פעמים הנתיב עצמו רץ

    @app.post("/enroll")
    @require_json("student", "course")
    def enroll():
        app.calls.append(request.get_json())
        return jsonify({"ok": True}), 201

    @app.get("/ping")
    @log_request
    def ping():
        return {"pong": True}, 202

    @app.get("/pong")
    @log_request                                # שני נתיבים עם אותו decorator: צריך @wraps
    def pong():
        return {"ping": True}

    return app


def test_require_json_lets_a_good_body_through(app):
    response = app.test_client().post("/enroll", json={"student": "1", "course": "101"})
    assert response.status_code == 201
    assert app.calls == [{"student": "1", "course": "101"}]


@pytest.mark.parametrize("kwargs", [
    {},                                          # אין גוף
    {"data": "oops"},                            # לא JSON
    {"json": ["1", "101"]},                      # JSON שאינו אובייקט
    {"json": {"student": "1"}},                  # חסר שדה
])
def test_require_json_blocks_before_the_view_runs(app, kwargs):
    response = app.test_client().post("/enroll", **kwargs)
    assert response.status_code == 400
    assert "course" in response.get_json()["error"]
    assert app.calls == []                       # הנתיב לא רץ בכלל


def test_log_request_logs_method_path_and_status(app, caplog):
    with caplog.at_level(logging.INFO, logger="studenthub"):
        response = app.test_client().get("/ping?x=1")
    assert response.status_code == 202           # התשובה עברה בלי שינוי
    assert "GET /ping?x=1 -> 202" in caplog.text


def test_wraps_keeps_the_original_name(app):
    assert app.view_functions["ping"].__name__ == "ping"
    assert app.view_functions["pong"].__name__ == "pong"
