# repositories.py - שכבת הגישה לנתונים (Data Access Layer)
#
# Repository = "אוסף של אובייקטים" שמסתיר איפה ואיך הם שמורים.
# מי שמשתמש בו (CourseService) שואל "תן לי את הקורסים של cs", ולא יודע אם התשובה הגיעה
# מ-dict בזיכרון, מקובץ, מ-SQLite או משרת אחר.
#
# החוזה (Protocol, כמו ICourseView במעבדה 6): כל מחלקה עם אותן מתודות "היא" Repository,
# גם בלי לרשת. בבדיקות (test_repositories.py) כל מימוש חייב לעבור את אותן בדיקות חוזה.
from typing import TYPE_CHECKING, Protocol

from student import Student

if TYPE_CHECKING:       # type hints only. A normal import is circular: cart_service -> services -> repositories
    from cart_service import CartItem


# ---------- קורסים ----------
# 🐍 פייתון: "..." (Ellipsis) = גוף ריק. ב-Protocol רק מתארים חתימה, לא מממשים.
#    "-> list[dict] | None" = רמז טיפוס: מחזיר רשימה של מילונים, או None.
#    פייתון לא אוכף רמזים. הם תיעוד שגם VS Code מבין (השלמה אוטומטית, אזהרות).
class ICourseRepository(Protocol):
    def departments(self) -> list[str]:
        """שמות כל המחלקות (גם מחלקה בלי קורסים)."""
        ...

    def courses_in(self, dept: str) -> list[dict] | None:
        """הקורסים של מחלקה: [{"id", "name", "prereqs", "price"}, ...].
        מחלקה שלא קיימת -> None. מחלקה ריקה -> []."""
        ...


class InMemoryCourseRepository:
    """המימוש הראשון: עוטף את ה-dict שהיה לנו מאז מעבדה 1."""

    def __init__(self, db: dict[str, list[dict]]):
        self._db = db

    def departments(self) -> list[str]:
        return list(self._db)

    def courses_in(self, dept: str) -> list[dict] | None:
        if dept not in self._db:
            return None
        # עותקים: מי שמקבל את הרשימה לא יכול לשנות בטעות את "בסיס הנתונים"
        #
        # 🐍 פייתון, מבחוץ פנימה:
        #    [ ... for course in self._db[dept]]  רשימה חדשה, איבר אחד לכל קורס (list comprehension)
        #    {**course, ...}                      מילון חדש. ** "שופך" לתוכו את כל המפתחות והערכים של course
        #    "prereqs": list(course["prereqs"])   מפתח שמופיע אחרי השפיכה דורס אותה. list(...) = רשימה חדשה
        #
        #    למה צריך גם את list(...)? כי {**course} מעתיק רק את המילון ("עותק רדוד").
        #    הרשימה שבתוכו הייתה נשארת אותה רשימה, משותפת למקור ולעותק:
        #        b = {**a};  b["prereqs"].append("999")   ->  גם a["prereqs"] השתנה!
        #
        #    אותו דבר בכתיבה ארוכה:
        #        result = []
        #        for course in self._db[dept]:
        #            new_course = dict(course)                         # עותק של המילון
        #            new_course["prereqs"] = list(course["prereqs"])   # עותק של הרשימה שבתוכו
        #            result.append(new_course)
        #        return result
        #    (ובשורה אחת, לכל עומק: copy.deepcopy(self._db[dept]))
        return [{**course, "prereqs": list(course["prereqs"])} for course in self._db[dept]]


# ---------- סטודנטים ----------
class IStudentRepository(Protocol):
    def all(self) -> list[Student]: ...

    def get(self, student_id: str) -> Student | None: ...


class InMemoryStudentRepository:
    def __init__(self, rows: list[dict]):
        # 🐍 פייתון: {מפתח: ערך for row in rows} בונה מילון (dict comprehension): id -> Student.
        #    row.get("is_excellent", False) = הערך, או False אם אין מפתח כזה (במקום KeyError).
        self._students = {row["id"]: Student(row["id"], row["name"], row["department"],
                                             is_excellent=row.get("is_excellent", False))
                          for row in rows}

    def all(self) -> list[Student]:
        return list(self._students.values())

    def get(self, student_id: str) -> Student | None:
        return self._students.get(student_id)       # .get: None אם אין סטודנט כזה (ולא KeyError)


# ---------- carts ----------
class ICartRepository(Protocol):
    """Stores the cart items of every student.

    It only stores. Business rules (no duplicates, prices) stay in CartService.
    There are two operations, because CartService does not need more than that.
    """

    def items_of(self, student_id: str) -> "list[CartItem]":
        """All the items in the student's cart.

        - No cart yet: returns [] (never None, never an error).
        - Order: the order in which the items were added, oldest first.
        - The list is a copy: changing it does not change what is stored.
        - Each student has a separate cart.
        """
        ...

    def add(self, student_id: str, item: "CartItem") -> None:
        """Adds one item to the end of the student's cart.

        - The first add creates the cart. No setup is needed before it.
        - The item is stored as given, including the price at the time of adding.
        - The caller must check first that the course is not in the cart.
        """
        ...


class InMemoryCartRepository:
    """Keeps the carts in a dict. They are lost when the process stops."""

    def __init__(self):
        self._carts: "dict[str, list[CartItem]]" = {}

    def items_of(self, student_id: str) -> "list[CartItem]":
        return list(self._carts.get(student_id, []))        # a copy, as the contract says

    def add(self, student_id: str, item: "CartItem") -> None:
        self._carts.setdefault(student_id, []).append(item)
