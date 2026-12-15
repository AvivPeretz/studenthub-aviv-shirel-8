# api_client.py - Remote Proxy: נראה כמו CourseService ו-CartService, אבל כל קריאה נוסעת ב-HTTP לשרת
#
# ל-CoursePresenter (ממעבדה 6) יש בדיוק אותן מתודות: get_departments, find_courses_by_dept, add, items...
# הוא לא יודע (ולא צריך לדעת) שמאחורי הקריאה יש רשת. זה הרווח מ-DI: מחליפים מימוש ב-Composition Root,
# וה-Presenter, ה-View והבדיקות שלהם לא משתנים.
#
# http = מי ששולח את הבקשות. ברירת המחדל: הספרייה requests. בבדיקות מזריקים מתאם ל-Flask test_client.
import requests

from cart_service import AddResult, CartItem
from student import Student

TIMEOUT = 5     # שניות. בלי timeout, שרת תקוע = חלון תקוע לנצח


class ApiError(Exception):
    """השרת החזיר תשובה שהלקוח לא יודע לפרש."""


class RemoteCourseService:
    def __init__(self, base_url: str, http=requests):
        self._base = base_url.rstrip("/")
        self._http = http

    def get_departments(self) -> list[str]:
        return self._get_json("/api/v1/departments")

    def find_courses_by_dept(self, dept: str):
        response = self._http.get(f"{self._base}/api/v1/courses", params={"dept": dept}, timeout=TIMEOUT)
        if response.status_code == 404:
            return None                 # אותו חוזה כמו CourseService המקומי: מחלקה לא קיימת -> None
        _expect(response, 200)
        return response.json()

    def get_formatted_prereqs(self, course: dict) -> str:
        return course["prereqs_text"]   # השרת כבר חישב. בלי קריאת רשת נוספת לכל דרישת קדם

    def calculate_price(self, strategy, base_price):
        return strategy.calculate_price(base_price)     # חישוב מקומי, לא צריך רשת

    def _get_json(self, path: str):
        response = self._http.get(f"{self._base}{path}", timeout=TIMEOUT)
        _expect(response, 200)
        return response.json()


class RemoteCartService:
    # קוד HTTP -> AddResult: התרגום ההפוך למה שהשרת עשה
    STATUS_TO_RESULT = {201: AddResult.ADDED, 409: AddResult.ALREADY_IN_CART}

    def __init__(self, base_url: str, http=requests):
        self._base = base_url.rstrip("/")
        self._http = http

    def add(self, student: Student, course_id: str) -> AddResult:
        response = self._http.post(f"{self._base}/api/v1/students/{student.id}/cart/items",
                                   json={"course_id": course_id}, timeout=TIMEOUT)
        if response.status_code in self.STATUS_TO_RESULT:
            return self.STATUS_TO_RESULT[response.status_code]
        if response.status_code == 404 and response.json().get("result") == AddResult.UNKNOWN_COURSE.value:
            return AddResult.UNKNOWN_COURSE
        raise ApiError(f"POST cart item: unexpected {response.status_code}")

    def items(self, student: Student) -> list[CartItem]:
        data = self._cart(student)
        return [CartItem(i["course_id"], i["name"], i["final_price"]) for i in data["items"]]

    def total(self, student: Student) -> float:
        return self._cart(student)["total"]

    def _cart(self, student: Student) -> dict:
        response = self._http.get(f"{self._base}/api/v1/students/{student.id}/cart", timeout=TIMEOUT)
        _expect(response, 200)
        return response.json()


def fetch_students(base_url: str, http=requests) -> dict[str, Student]:
    """הסטודנטים מגיעים עכשיו מהשרת, ולא מרשימה שכתובה בקוד של הלקוח."""
    response = http.get(f"{base_url.rstrip('/')}/api/v1/students", timeout=TIMEOUT)
    _expect(response, 200)
    return {s["id"]: Student(s["id"], s["name"], s["department"], is_excellent=s["is_excellent"])
            for s in response.json()}


def _expect(response, status: int):
    if response.status_code != status:
        raise ApiError(f"Expected HTTP {status}, got {response.status_code}")
