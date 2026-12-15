# test_presenter.py - בדיקות למסך, בלי לפתוח מסך
#
# הרעיון: במקום חלון אמיתי, מזריקים ל-Presenter "View מזויף" (Mock).
# ה-Mock זוכר כל קריאה שקיבלה, ואנחנו בודקים: מה ה-Presenter אמר למסך להציג?
#
# Mock(spec=ICourseView): ה-Mock מכיר רק את המתודות של הממשק.
# אם ה-Presenter יקרא למתודה שלא קיימת בממשק (טעות כתיב, או מתודה של Qt), הבדיקה תיכשל.
from unittest.mock import Mock

import pytest

from cart_service import AddResult, CartItem, CartService
from course_presenter import CoursePresenter
from interfaces import CourseRow, ICourseView
from repositories import InMemoryCourseRepository
from services import CourseService
from student import Student

TEST_DB = {
    "cs": [
        {"id": "101", "name": "Intro", "prereqs": [], "price": 100},
        {"id": "202", "name": "DS", "prereqs": ["101"], "price": 150},
    ],
    "math": [],
}

STUDENTS = {
    "1": Student("1", "Dana", "cs"),
    "3": Student("3", "Noa", "cs", is_excellent=True),
}


@pytest.fixture
def view():
    v = Mock(spec=ICourseView)
    v.get_selected_student_id.return_value = "1"      # "המשתמש בחר" את דנה
    v.get_selected_department.return_value = "cs"     # ואת cs
    return v


@pytest.fixture
def cart():
    # step-4: גם את העגלה מחליפים ב-Mock. בודקים את ה-Presenter, לא את העגלה
    c = Mock(spec=CartService)
    c.items.return_value = []
    c.total.return_value = 0
    return c


@pytest.fixture
def presenter(view, cart):
    return CoursePresenter(view, CourseService(InMemoryCourseRepository(TEST_DB)), cart, STUDENTS)


def test_selection_shows_courses_with_student_discount(presenter, view):
    # ACT: ה-View מדווח "הבחירה השתנתה"
    presenter.on_selection_changed()

    # ASSERT: ה-Presenter אמר למסך להציג בדיוק את השורות האלה
    view.show_courses.assert_called_once_with([
        CourseRow("101", "Intro", "None", "100.00", "90.00", True),
        CourseRow("202", "DS", "Intro (101)", "150.00", "135.00", True),
    ])


def test_selection_shows_status_line(presenter, view):
    presenter.on_selection_changed()
    view.show_status.assert_called_once_with("2 courses in 'cs' - prices for Dana")


def test_excellent_student_gets_25_percent(presenter, view):
    view.get_selected_student_id.return_value = "3"     # נועה, מצטיינת
    presenter.on_selection_changed()

    rows = view.show_courses.call_args.args[0]          # הארגומנט הראשון של הקריאה
    assert [r.final_price for r in rows] == ["75.00", "112.50"]


def test_empty_department_shows_empty_list_and_message(presenter, view):
    view.get_selected_department.return_value = "math"
    presenter.on_selection_changed()

    view.show_courses.assert_called_once_with([])
    view.show_status.assert_called_once_with("No courses in 'math' yet")


def test_start_fills_choices_then_shows_courses(presenter, view):
    presenter.start()

    view.set_students.assert_called_once_with([("1", "Dana (cs)"), ("3", "Noa (cs, excellent)")])
    view.set_departments.assert_called_once_with(["cs", "math"])
    view.show_courses.assert_called_once()
    # הסדר חשוב: קודם ממלאים את התפריטים, ורק אז מציגים קורסים
    names = [c[0] for c in view.mock_calls]
    assert names.index("set_departments") < names.index("show_courses")


# --- step-4: העגלה ---

def test_add_clicked_adds_for_selected_student_and_reports(presenter, view, cart):
    cart.add.return_value = AddResult.ADDED
    cart.items.return_value = [CartItem("101", "Intro", 90.0)]
    cart.total.return_value = 90.0

    presenter.on_add_clicked("101")

    cart.add.assert_called_once_with(STUDENTS["1"], "101")       # בשם דנה, הסטודנטית שנבחרה
    view.show_card_status.assert_called_once_with("101", "Added to your cart")
    view.show_cart_summary.assert_called_once_with(1, "90.00")


@pytest.mark.parametrize("result, message", [
    (AddResult.ALREADY_IN_CART, "Already in your cart"),
    (AddResult.UNKNOWN_COURSE, "Course not found"),
])
def test_add_clicked_shows_message_per_result(presenter, view, cart, result, message):
    cart.add.return_value = result
    presenter.on_add_clicked("101")
    view.show_card_status.assert_called_once_with("101", message)


def test_switching_student_shows_their_cart(presenter, view, cart):
    view.get_selected_student_id.return_value = "3"
    presenter.on_selection_changed()
    cart.items.assert_called_with(STUDENTS["3"])
    view.show_cart_summary.assert_called_once_with(0, "0.00")
