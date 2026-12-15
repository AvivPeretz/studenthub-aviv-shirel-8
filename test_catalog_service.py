# test_catalog_service.py - הלוגיקה העסקית נבדקת בלי Flask, בלי HTTP ובלי JSON
#
# עד step-1 התמחור ישב בתוך הקונטרולר, ואפשר היה לבדוק אותו רק דרך test_client.
# עכשיו הוא ב-CatalogService: אובייקט פייתון רגיל, עם בדיקות יחידה רגילות.
import pytest

from catalog_service import CatalogService, PricedCourse
from repositories import InMemoryCourseRepository
from services import CourseService
from strategies import DefaultStrategy
from student import Student

DB = {
    "cs": [
        {"id": "101", "name": "Intro", "prereqs": [], "price": 100},
        {"id": "202", "name": "DS", "prereqs": ["101"], "price": 150},
    ],
    "math": [],
}
DANA = Student("1", "Dana", "cs")


@pytest.fixture
def catalog():
    return CatalogService(CourseService(InMemoryCourseRepository(DB)))


def test_price_list_for_student(catalog):
    ds = catalog.price_list("cs", DANA)[1]
    assert ds == PricedCourse("202", "DS", ["101"], "Intro (101)", 150.0, 135.0)   # 10% לדנה על cs


def test_price_list_without_student_has_no_discount(catalog):
    assert [c.final_price for c in catalog.price_list("cs")] == [100.0, 150.0]


def test_unknown_department_is_none_and_empty_is_empty(catalog):
    assert catalog.price_list("art", DANA) is None
    assert catalog.price_list("math", DANA) == []


def test_pricing_policy_is_injected():
    no_discounts = CatalogService(CourseService(InMemoryCourseRepository(DB)),
                                  pricing_policy=lambda student, dept: DefaultStrategy())
    assert no_discounts.price_list("cs", DANA)[0].final_price == 100.0
