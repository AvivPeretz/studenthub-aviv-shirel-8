# cart_service.py - עגלת הקורסים של כל סטודנט (Model)
#
# החלטות עיצוב:
# - לכל סטודנט עגלה משלו (student.id -> פריטים). מחליפים סטודנט במסך? רואים את העגלה שלו.
# - add מחזיר AddResult (enum) ולא True/False או חריגה: שלוש תוצאות שונות,
#   וכל אחת הופכת בממשק להודעה אחרת. אי אפשר "לשכוח" לטפל באחת מהן בשקט.
# - המחיר נשמר ברגע ההוספה (CartItem.final_price), כמו בחנות: מה שראית כשהוספת.
from dataclasses import dataclass
from enum import Enum

from pricing_policy import choose_pricing_strategy
from repositories import ICartRepository, InMemoryCartRepository
from services import CourseService
from student import Student


class AddResult(Enum):
    ADDED = "added"
    ALREADY_IN_CART = "already_in_cart"
    UNKNOWN_COURSE = "unknown_course"


@dataclass(frozen=True)
class CartItem:
    course_id: str
    name: str
    final_price: float


class CartService:
    def __init__(self, course_service: CourseService, pricing_policy=choose_pricing_strategy,
                 carts: ICartRepository | None = None):
        self._courses = course_service          # DI: הקטלוג
        self._policy = pricing_policy           # DI: איך בוחרים הנחה (אפשר להזריק אחרת בבדיקה)
        # The server always passes a repository (see create_app).
        # None keeps older callers working (app.py, old tests): a cart in memory, like before.
        self._carts = carts if carts is not None else InMemoryCartRepository()

    def add(self, student: Student, course_id: str) -> AddResult:
        found = self._find_course(course_id)
        if found is None:
            return AddResult.UNKNOWN_COURSE
        course, dept = found

        if any(item.course_id == course_id for item in self._carts.items_of(student.id)):
            return AddResult.ALREADY_IN_CART

        strategy = self._policy(student, dept)
        final_price = self._courses.calculate_price(strategy, course["price"])
        self._carts.add(student.id, CartItem(course_id, course["name"], final_price))
        return AddResult.ADDED

    def items(self, student: Student) -> list[CartItem]:
        return self._carts.items_of(student.id)          # עותק: מבחוץ אי אפשר לשנות את העגלה

    def total(self, student: Student) -> float:
        return sum(item.final_price for item in self.items(student))

    def _find_course(self, course_id):
        """(course, dept) לפי מזהה, דרך ה-API הציבורי של הקטלוג בלבד."""
        for dept in self._courses.get_departments():
            for course in self._courses.find_courses_by_dept(dept):
                if course["id"] == course_id:
                    return course, dept
        return None
