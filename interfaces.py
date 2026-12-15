# interfaces.py - החוזה בין ה-Presenter למסך
#
# ה-Presenter מדבר רק עם הממשק הזה. הוא לא יודע אם מולו חלון PyQt, Activity באנדרואיד,
# או Mock בבדיקה.
#
# למה Protocol ולא ABC (כמו IPricingStrategy)? מחלקות של Qt לא יכולות לרשת גם מ-ABC
# (metaclass conflict). Protocol הוא "ממשק בלי ירושה": מי שיש לו את המתודות האלה, מתאים.
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class CourseRow:
    """שורה אחת כפי שהמסך מציג אותה: הכול כבר מחושב ומעוצב. למסך נשאר רק לצייר."""
    course_id: str
    name: str
    prereqs: str
    price: str          # "150.00"
    final_price: str    # "135.00"
    discounted: bool


class ICourseView(Protocol):
    # --- ה-Presenter ממלא את המסך ---
    def set_students(self, students: list[tuple[str, str]]) -> None: ...   # [(id, label), ...]
    def set_departments(self, departments: list[str]) -> None: ...
    def show_courses(self, rows: list[CourseRow]) -> None: ...
    def show_status(self, text: str) -> None: ...
    def show_card_status(self, course_id: str, text: str) -> None: ...      # step-4
    def show_cart_summary(self, count: int, total: str) -> None: ...        # step-4

    # --- ה-Presenter שואל את המסך מה המשתמש בחר ---
    def get_selected_student_id(self) -> str: ...
    def get_selected_department(self) -> str: ...
