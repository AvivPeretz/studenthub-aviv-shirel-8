# test_cart_service.py
import pytest

from cart_service import AddResult, CartItem, CartService
from repositories import InMemoryCourseRepository
from services import CourseService
from student import Student
from strategies import DefaultStrategy

DB = {
    "cs": [{"id": "101", "name": "Intro", "prereqs": [], "price": 100}],
    "math": [{"id": "901", "name": "Calc", "prereqs": [], "price": 120}],
}
DANA = Student("1", "Dana", "cs")
YOSSI = Student("2", "Yossi", "math")


@pytest.fixture
def cart():
    return CartService(CourseService(InMemoryCourseRepository(DB)))


def test_add_existing_course(cart):
    assert cart.add(DANA, "101") is AddResult.ADDED
    assert cart.items(DANA) == [CartItem("101", "Intro", 90.0)]     # 10% לדנה על cs


def test_add_twice_is_reported_not_duplicated(cart):
    cart.add(DANA, "101")
    assert cart.add(DANA, "101") is AddResult.ALREADY_IN_CART
    assert len(cart.items(DANA)) == 1


def test_unknown_course(cart):
    assert cart.add(DANA, "999") is AddResult.UNKNOWN_COURSE
    assert cart.items(DANA) == []


def test_each_student_has_own_cart(cart):
    cart.add(DANA, "101")
    assert cart.items(YOSSI) == []


def test_total_uses_price_per_department(cart):
    cart.add(YOSSI, "101")      # cs למתמטיקאי: בלי הנחה = 100
    cart.add(YOSSI, "901")      # math למתמטיקאי: 120 - 20 = 100
    assert cart.total(YOSSI) == 200


def test_pricing_policy_is_injected():
    no_discounts = CartService(CourseService(InMemoryCourseRepository(DB)), pricing_policy=lambda s, d: DefaultStrategy())
    no_discounts.add(DANA, "101")
    assert no_discounts.total(DANA) == 100


def test_items_returns_a_copy(cart):
    cart.add(DANA, "101")
    cart.items(DANA).clear()
    assert len(cart.items(DANA)) == 1
