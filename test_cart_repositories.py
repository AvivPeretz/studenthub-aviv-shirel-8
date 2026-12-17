# test_cart_repositories.py - contract tests for ICartRepository (STU-801)
#
# Every test that uses the cart_repo fixture runs once for each implementation.
# A new implementation is added to params and must pass the same tests.
import pytest

from cart_service import AddResult, CartItem, CartService
from data import COURSES_DB, STUDENTS_DB
from repositories import InMemoryCartRepository, InMemoryCourseRepository, InMemoryStudentRepository
from server import create_app
from services import CourseService
from sqlite_repository import SqliteCartRepository, SqliteCourseRepository
from student import Student

INTRO = CartItem("101", "Intro to CS", 90.0)
ALGO = CartItem("303", "Algorithms", 180.0)
CALC = CartItem("901", "Calculus 1", 120.0)
DANA = Student("1", "Dana", "cs")


def make_cart_repo(kind, tmp_path):
    if kind == "memory":
        return InMemoryCartRepository()
    if kind == "sqlite":
        return SqliteCartRepository(str(tmp_path / "carts.db"))     # a new file for each test
    raise ValueError(kind)


@pytest.fixture(params=["memory", "sqlite"])
def cart_repo(request, tmp_path):
    return make_cart_repo(request.param, tmp_path)


# ---------- the contract ----------
def test_student_without_a_cart_gets_an_empty_list(cart_repo):
    assert cart_repo.items_of("1") == []


def test_items_come_back_as_they_were_added(cart_repo):
    cart_repo.add("1", INTRO)
    assert cart_repo.items_of("1") == [INTRO]


def test_items_keep_the_order_of_adding(cart_repo):
    for item in (CALC, INTRO, ALGO):        # not sorted by id or by name
        cart_repo.add("1", item)
    assert cart_repo.items_of("1") == [CALC, INTRO, ALGO]


def test_each_student_has_a_separate_cart(cart_repo):
    cart_repo.add("1", INTRO)
    cart_repo.add("2", CALC)
    cart_repo.add("2", INTRO)               # the same course can be in two carts
    assert cart_repo.items_of("1") == [INTRO]
    assert cart_repo.items_of("2") == [CALC, INTRO]


def test_changing_the_returned_list_does_not_change_the_cart(cart_repo):
    cart_repo.add("1", INTRO)
    cart_repo.items_of("1").clear()
    cart_repo.items_of("1").append(ALGO)
    assert cart_repo.items_of("1") == [INTRO]


# ---------- only SQLite: two requests at the same moment ----------
class StaleCartRepository(SqliteCartRepository):
    """Always shows an empty cart, like a request that checked before the other one was saved."""

    def items_of(self, student_id):
        return []


def test_same_course_from_two_requests_at_once_is_saved_once(tmp_path):
    path = str(tmp_path / "carts.db")
    app = create_app(InMemoryCourseRepository(COURSES_DB), InMemoryStudentRepository(STUDENTS_DB),
                     StaleCartRepository(path))
    for _ in range(2):
        response = app.test_client().post("/api/v1/students/1/cart/items", json={"course_id": "101"})
        assert response.status_code == 201      # the second one does not fail with 500
    assert SqliteCartRepository(path).items_of("1") == [INTRO]


# ---------- CartService works the same on every implementation ----------
def test_cart_service_uses_the_injected_repository(cart_repo):
    cart = CartService(CourseService(InMemoryCourseRepository(COURSES_DB)), carts=cart_repo)
    assert cart.add(DANA, "101") is AddResult.ADDED
    assert cart.add(DANA, "101") is AddResult.ALREADY_IN_CART
    assert cart.add(DANA, "999") is AddResult.UNKNOWN_COURSE
    assert cart_repo.items_of("1") == [INTRO]
    assert cart.items(DANA) == [INTRO]
    assert cart.total(DANA) == 90.0


# ---------- restart: two apps on the same file ----------
def make_sqlite_client(path):
    courses = SqliteCourseRepository(path)
    courses.seed(COURSES_DB)
    app = create_app(courses, InMemoryStudentRepository(STUDENTS_DB), SqliteCartRepository(path))
    return app.test_client()


def test_cart_survives_a_server_restart(tmp_path):
    path = str(tmp_path / "studenthub.db")      # courses and carts in the same file, like the real server
    before = make_sqlite_client(path)
    assert before.post("/api/v1/students/1/cart/items", json={"course_id": "101"}).status_code == 201

    after = make_sqlite_client(path)
    cart = after.get("/api/v1/students/1/cart").get_json()
    assert [item["course_id"] for item in cart["items"]] == ["101"]
    assert cart["total"] == 90.0
    again = after.post("/api/v1/students/1/cart/items", json={"course_id": "101"})
    assert again.status_code == 409             # the new app knows the course is already there
