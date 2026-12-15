# test_api_client.py - בודקים את ה-Proxy מול השרת האמיתי (create_app), בלי רשת
#
# FlaskHttp נראה כמו הספרייה requests (get/post שמחזירים תשובה עם status_code ו-json()),
# אבל שולח כל בקשה ישר ל-Flask test_client. מזריקים אותו ל-Proxy במקום requests.
from unittest.mock import Mock

import pytest

from api_client import RemoteCartService, RemoteCourseService, fetch_students
from cart_service import AddResult, CartItem, CartService
from course_presenter import CoursePresenter
from data import COURSES_DB, STUDENTS_DB
from interfaces import ICourseView
from repositories import InMemoryCourseRepository, InMemoryStudentRepository
from server import create_app
from services import CourseService


class _Response:
    def __init__(self, flask_response):
        self.status_code = flask_response.status_code
        self._data = flask_response.get_json()

    def json(self):
        return self._data


class FlaskHttp:
    def __init__(self, client):
        self._client = client

    def get(self, url, params=None, timeout=None):
        return _Response(self._client.get(url, query_string=params))

    def post(self, url, json=None, timeout=None):
        return _Response(self._client.post(url, json=json))


@pytest.fixture
def http():
    # מעבדה 8: אפליקציה חדשה לכל בדיקה (create_app). בלי monkeypatch
    app = create_app(InMemoryCourseRepository(COURSES_DB), InMemoryStudentRepository(STUDENTS_DB))
    return FlaskHttp(app.test_client())


@pytest.fixture
def students(http):
    return fetch_students("", http=http)


def test_fetch_students_builds_student_objects(students):
    assert students["3"].name == "Noa"
    assert students["3"].is_excellent is True


def test_remote_catalog_matches_contract(http):
    remote = RemoteCourseService("", http=http)
    assert remote.get_departments() == ["cs", "math"]
    assert remote.find_courses_by_dept("physics") is None          # אותו חוזה כמו המקומי
    assert remote.find_courses_by_dept("cs")[1]["id"] == "202"


def test_add_result_survives_the_round_trip(http, students):
    """AddResult -> קוד HTTP (בשרת) -> AddResult (בלקוח)."""
    cart = RemoteCartService("", http=http)
    dana = students["1"]
    assert cart.add(dana, "101") is AddResult.ADDED
    assert cart.add(dana, "101") is AddResult.ALREADY_IN_CART
    assert cart.add(dana, "999") is AddResult.UNKNOWN_COURSE
    assert cart.items(dana) == [CartItem("101", "Intro to CS", 90.0)]
    assert cart.total(dana) == 90.0


def test_presenter_shows_the_same_screen_local_or_remote(http, students):
    """הוכחה: אותו Presenter, Model מקומי מול Model מרוחק -> בדיוק אותן קריאות למסך."""
    def screen_calls(course_service, cart_service):
        view = Mock(spec=ICourseView)
        view.get_selected_student_id.return_value = "1"
        view.get_selected_department.return_value = "cs"
        presenter = CoursePresenter(view, course_service, cart_service, students)
        presenter.start()
        presenter.on_add_clicked("202")
        return view.mock_calls

    local_courses = CourseService(InMemoryCourseRepository(COURSES_DB))
    local = screen_calls(local_courses, CartService(local_courses))
    remote = screen_calls(RemoteCourseService("", http=http), RemoteCartService("", http=http))
    assert remote == local
