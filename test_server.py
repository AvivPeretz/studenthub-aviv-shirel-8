# test_server.py - בודקים את ה-API בלי להריץ שרת ובלי רשת
#
# app.test_client() הוא "דפדפן מזויף": שולח בקשת HTTP ישר לאפליקציית ה-Flask, בתוך אותו תהליך.
# בודקים את מה שהלקוח רואה: קוד סטטוס + JSON.
#
# מעבדה 8 step-2: אין יותר monkeypatch ואין fresh_cart.
# כל בדיקה קוראת ל-create_app ומקבלת אפליקציה חדשה, עם עגלה חדשה. אין מה "לנקות".
import pytest

from data import COURSES_DB, STUDENTS_DB
from repositories import InMemoryCourseRepository, InMemoryStudentRepository
from server import create_app


@pytest.fixture
def client():
    app = create_app(InMemoryCourseRepository(COURSES_DB), InMemoryStudentRepository(STUDENTS_DB))
    return app.test_client()


def add(client, student_id, course_id):
    return client.post(f"/api/v1/students/{student_id}/cart/items", json={"course_id": course_id})


# ---------- קטלוג ----------
def test_departments(client):
    response = client.get("/api/v1/departments")
    assert response.status_code == 200
    assert response.get_json() == ["cs", "math"]


def test_students_list(client):
    names = [s["name"] for s in client.get("/api/v1/students").get_json()]
    assert names == ["Dana", "Yossi", "Noa"]


def test_courses_with_personal_price(client):
    response = client.get("/api/v1/courses?dept=cs&student=1")       # דנה: 10% על cs
    assert response.status_code == 200
    intro = response.get_json()[0]
    assert intro["id"] == "101"
    assert intro["price"] == 100.0
    assert intro["final_price"] == 90.0


def test_courses_without_student_have_no_discount(client):
    courses = client.get("/api/v1/courses", query_string={"dept": "math"}).get_json()
    assert [c["final_price"] for c in courses] == [c["price"] for c in courses]


@pytest.mark.parametrize("url, status", [
    ("/api/v1/courses", 400),                          # חסר dept
    ("/api/v1/courses?dept=physics", 404),             # מחלקה שלא קיימת
    ("/api/v1/courses?dept=cs&student=42", 404),       # סטודנט שלא קיים
])
def test_courses_errors(client, url, status):
    response = client.get(url)
    assert response.status_code == status
    assert "error" in response.get_json()


# ---------- עגלה: AddResult -> קוד HTTP ----------
def test_add_returns_201_and_location(client):
    response = add(client, "1", "101")
    assert response.status_code == 201
    assert response.headers["Location"] == "/api/v1/students/1/cart"
    assert response.get_json()["count"] == 1


def test_add_twice_returns_409(client):
    add(client, "1", "101")
    response = add(client, "1", "101")
    assert response.status_code == 409
    assert response.get_json()["result"] == "already_in_cart"


def test_add_unknown_course_returns_404(client):
    response = add(client, "1", "999")
    assert response.status_code == 404
    assert response.get_json()["result"] == "unknown_course"


def test_add_for_unknown_student_returns_404(client):
    assert add(client, "42", "101").status_code == 404


@pytest.mark.parametrize("kwargs", [
    {},                                                # אין גוף בכלל
    {"data": "oops"},                                  # גוף שאינו JSON
    {"json": {"id": "101"}},                           # JSON בלי course_id
    {"json": ["101"]},                                 # JSON שאינו אובייקט
])
def test_add_bad_body_returns_400(client, kwargs):
    response = client.post("/api/v1/students/1/cart/items", **kwargs)
    assert response.status_code == 400


def test_cart_keeps_items_with_price(client):
    add(client, "2", "101")      # יוסי (math): cs בלי הנחה = 100
    add(client, "2", "901")      # math למתמטיקאי: 120 - 20 = 100
    cart = client.get("/api/v1/students/2/cart").get_json()
    assert cart["count"] == 2
    assert cart["total"] == 200.0
    assert client.get("/api/v1/students/1/cart").get_json()["count"] == 0    # לדנה עגלה משלה


def test_cart_of_unknown_student_returns_404(client):
    assert client.get("/api/v1/students/42/cart").status_code == 404


# ---------- step-2: מה קנינו מ-create_app (DI) ----------
def make_app(courses_db=COURSES_DB):
    return create_app(InMemoryCourseRepository(courses_db), InMemoryStudentRepository(STUDENTS_DB))


def test_each_app_has_its_own_cart():
    first, second = make_app().test_client(), make_app().test_client()
    add(first, "1", "101")
    assert second.get("/api/v1/students/1/cart").get_json()["count"] == 0


def test_any_catalog_can_be_injected():
    art = {"art": [{"id": "1", "name": "Drawing", "prereqs": [], "price": 50}]}
    client = make_app(art).test_client()
    assert client.get("/api/v1/departments").get_json() == ["art"]
    assert client.get("/api/v1/courses?dept=art&student=1").get_json()[0]["final_price"] == 50.0


# ---------- step-4: אותו API, מעל SQLite ----------
def test_api_over_sqlite(tmp_path):
    from sqlite_repository import SqliteCourseRepository
    courses = SqliteCourseRepository(str(tmp_path / "api.db"))
    courses.seed(COURSES_DB)
    client = create_app(courses, InMemoryStudentRepository(STUDENTS_DB)).test_client()
    algo = client.get("/api/v1/courses?dept=cs&student=1").get_json()[2]
    assert algo["prereqs_text"] == "Data Structures (202), Intro to CS (101)"
    assert algo["final_price"] == 180.0                    # 200 - 10%
    assert add(client, "1", "303").status_code == 201
