# sqlite_repository.py - מימוש שני ל-ICourseRepository: הקורסים בקובץ SQLite
#
# אותו חוזה בדיוק כמו InMemoryCourseRepository (departments, courses_in).
# CourseService, CatalogService, CartService והקונטרולרים לא יודעים שהוא קיים.
# מחברים אותו בשורה אחת: ב-Composition Root (server.py, __main__).
#
# sqlite3 מגיע עם פייתון. אין מה להתקין.
import sqlite3
from contextlib import contextmanager

from cart_service import CartItem

SCHEMA = """
CREATE TABLE IF NOT EXISTS departments (name TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS courses (
    id    TEXT PRIMARY KEY,
    dept  TEXT NOT NULL REFERENCES departments(name),
    name  TEXT NOT NULL,
    price NUMERIC NOT NULL
);
CREATE TABLE IF NOT EXISTS prereqs (
    course_id TEXT NOT NULL REFERENCES courses(id),
    prereq_id TEXT NOT NULL,
    position  INTEGER NOT NULL
);
"""


CART_SCHEMA = """
CREATE TABLE IF NOT EXISTS cart_items (
    position    INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id  TEXT NOT NULL,
    course_id   TEXT NOT NULL,
    name        TEXT NOT NULL,
    final_price REAL NOT NULL,
    UNIQUE (student_id, course_id)
);
"""


class _SqliteRepository:
    """Shared by all the SQLite repositories: creates the tables and opens connections."""

    def __init__(self, path: str, schema: str):
        self._path = path
        with self._connect() as db:
            db.executescript(schema)

    # 🐍 פייתון: @contextmanager הופך פונקציה עם yield למשהו שכותבים אחרי with:
    #        with self._connect() as db:   <- רץ מה שלפני ה-yield (connect). db = מה שה-yield מוסר
    #            db.execute(...)            <- הגוף של ה-with רץ "בתוך" ה-yield
    #                                       <- ביציאה, גם בחריגה: רץ מה שאחרי ה-yield (finally: close)
    #    ו-"with db:" הפנימי (של sqlite3): commit אם הגוף הצליח, rollback אם הייתה חריגה.
    #    כך אי אפשר "לשכוח" לסגור חיבור, גם כשיש return באמצע.
    @contextmanager
    def _connect(self):
        """חיבור קצר לכל פעולה: commit בסוף (או rollback בשגיאה), ותמיד close.
        (Flask מריץ בקשות ב-Threads שונים, וחיבור SQLite לא עובר בין Threads.)"""
        db = sqlite3.connect(self._path)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()


class SqliteCourseRepository(_SqliteRepository):
    def __init__(self, path: str):
        super().__init__(path, SCHEMA)

    def seed(self, data: dict[str, list[dict]]) -> None:
        """טוען נתונים התחלתיים, רק אם הטבלה ריקה (כדי לא לדרוס שינויים בהרצה הבאה)."""
        with self._connect() as db:
            if db.execute("SELECT COUNT(*) FROM departments").fetchone()[0]:
                return
            for dept, courses in data.items():
                # 🐍 (dept,) = tuple עם איבר אחד. בלי הפסיק, (dept) הוא סתם dept בסוגריים.
                #    ה-? מתמלא מה-tuple. אף פעם לא f-string בתוך SQL (SQL Injection).
                db.execute("INSERT INTO departments VALUES (?)", (dept,))
                for course in courses:
                    db.execute("INSERT INTO courses VALUES (?, ?, ?, ?)",
                               (course["id"], dept, course["name"], course["price"]))
                    # 🐍 enumerate: זוגות (מיקום, ערך): ["202", "101"] -> (0, "202"), (1, "101").
                    #    executemany: אותה פקודה לכל tuple ברשימה.
                    db.executemany("INSERT INTO prereqs VALUES (?, ?, ?)",
                                   [(course["id"], p, i) for i, p in enumerate(course["prereqs"])])

    # ---------- החוזה (ICourseRepository) ----------
    def departments(self) -> list[str]:
        with self._connect() as db:
            return [row["name"] for row in db.execute("SELECT name FROM departments ORDER BY rowid")]

    def courses_in(self, dept: str) -> list[dict] | None:
        with self._connect() as db:
            if db.execute("SELECT 1 FROM departments WHERE name = ?", (dept,)).fetchone() is None:
                return None
            rows = db.execute("SELECT id, name, price FROM courses WHERE dept = ? ORDER BY rowid",
                              (dept,)).fetchall()
            return [{"id": row["id"], "name": row["name"],
                     "prereqs": self._prereqs_of(db, row["id"]), "price": row["price"]}
                    for row in rows]

    @staticmethod       # 🐍 מתודה בלי self: לא צריכה את האובייקט, רק עוזרת למחלקה
    def _prereqs_of(db, course_id: str) -> list[str]:
        rows = db.execute("SELECT prereq_id FROM prereqs WHERE course_id = ? ORDER BY position",
                          (course_id,))
        return [row["prereq_id"] for row in rows]


class SqliteCartRepository(_SqliteRepository):
    """ICartRepository in SQLite. It can use the same file as the courses."""

    def __init__(self, path: str):
        super().__init__(path, CART_SCHEMA)

    def items_of(self, student_id: str) -> list[CartItem]:
        with self._connect() as db:
            rows = db.execute("SELECT course_id, name, final_price FROM cart_items"
                              " WHERE student_id = ? ORDER BY position", (student_id,))
            return [CartItem(row["course_id"], row["name"], row["final_price"]) for row in rows]

    def add(self, student_id: str, item: CartItem) -> None:
        with self._connect() as db:
            db.execute("INSERT INTO cart_items (student_id, course_id, name, final_price)"
                       # two requests at the same moment: the second one is ignored, not an error
                       " VALUES (?, ?, ?, ?) ON CONFLICT (student_id, course_id) DO NOTHING",
                       (student_id, item.course_id, item.name, item.final_price))
