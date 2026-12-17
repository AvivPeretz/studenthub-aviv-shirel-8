# test_repositories.py - בדיקות חוזה (Contract Tests) ל-Repository
#
# הבדיקות לא בודקות "איך" (dict? SQL?) אלא "מה": מה כל Repository חייב להבטיח למי שמשתמש בו.
# ה-fixture מקבל רשימת מימושים (params). כל בדיקה רצה פעם אחת לכל מימוש.
# step-4: הוספנו את SQLite לרשימה (params). אותן בדיקות, בלי לשנות אף אחת.
import pytest

from course_logging import LoggingCourseRepository
from repositories import InMemoryCourseRepository, InMemoryStudentRepository
from sqlite_repository import SqliteCourseRepository, SqliteStudentRepository

TEST_DB = {
    "cs": [
        {"id": "101", "name": "Intro", "prereqs": [], "price": 100},
        {"id": "303", "name": "Algo", "prereqs": ["202", "101"], "price": 200},
    ],
    "math": [{"id": "901", "name": "Calc", "prereqs": [], "price": 120}],
    "physics": [],                                          # מחלקה בלי קורסים
}


def make_course_repo(kind, data, tmp_path):
    if kind == "memory":
        return InMemoryCourseRepository(data)
    if kind == "sqlite":
        repo = SqliteCourseRepository(str(tmp_path / "test.db"))    # קובץ חדש לכל בדיקה
        repo.seed(data)
        return repo
    if kind == "logging":
        return LoggingCourseRepository(InMemoryCourseRepository(data))
    raise ValueError(kind)


@pytest.fixture(params=["memory", "sqlite", "logging"])
def repo(request, tmp_path):
    return make_course_repo(request.param, TEST_DB, tmp_path)


def test_departments_include_empty_ones(repo):
    assert sorted(repo.departments()) == ["cs", "math", "physics"]


def test_courses_in_keeps_order_and_shape(repo):
    courses = repo.courses_in("cs")
    assert [c["id"] for c in courses] == ["101", "303"]
    assert courses[1] == {"id": "303", "name": "Algo", "prereqs": ["202", "101"], "price": 200}


def test_unknown_department_is_none_and_empty_is_empty_list(repo):
    assert repo.courses_in("art") is None
    assert repo.courses_in("physics") == []


def test_caller_cannot_change_the_stored_data(repo):
    repo.courses_in("cs")[0]["prereqs"].append("999")
    repo.courses_in("cs").clear()
    assert repo.courses_in("cs")[0]["prereqs"] == []


# ---------- סטודנטים ----------
TEST_STUDENTS = [
    {"id": "1", "name": "Dana", "department": "cs"},
    {"id": "3", "name": "Noa", "department": "cs", "is_excellent": True},
]


@pytest.fixture(params=["memory", "sqlite"])
def students(request, tmp_path):
    if request.param == "memory":
        return InMemoryStudentRepository(TEST_STUDENTS)
    repo = SqliteStudentRepository(str(tmp_path / "students.db"))
    repo.seed(TEST_STUDENTS)
    return repo


def test_student_repository(students):
    assert [s.name for s in students.all()] == ["Dana", "Noa"]
    assert students.get("3").is_excellent is True
    assert students.get("42") is None


# ---------- רק ל-SQLite ----------
def test_sqlite_keeps_data_between_instances(tmp_path):
    """"שרת" ראשון טוען נתונים. "שרת" שני (אחרי הפעלה מחדש) פותח את אותו קובץ ורואה אותם."""
    path = str(tmp_path / "studenthub.db")
    SqliteCourseRepository(path).seed(TEST_DB)
    again = SqliteCourseRepository(path)
    again.seed({"art": []})                                 # לא דורס: ה-DB כבר לא ריק
    assert again.courses_in("cs")[1]["prereqs"] == ["202", "101"]
    assert again.courses_in("art") is None


def test_sqlite_seed_does_not_overwrite_students(tmp_path):
    path = str(tmp_path / "studenthub.db")
    SqliteStudentRepository(path).seed(TEST_STUDENTS)
    again = SqliteStudentRepository(path)
    again.seed([{"id": "9", "name": "Other", "department": "math"}])
    assert [s.id for s in again.all()] == ["1", "3"]
