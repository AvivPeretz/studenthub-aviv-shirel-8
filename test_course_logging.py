# test_course_logging.py - tests for LoggingCourseRepository (bonus)
import logging

from course_logging import LoggingCourseRepository
from data import COURSES_DB, STUDENTS_DB
from repositories import InMemoryCourseRepository, InMemoryStudentRepository
from server import create_app


def test_every_call_is_logged_and_the_answer_is_the_same(caplog):
    inner = InMemoryCourseRepository(COURSES_DB)
    repo = LoggingCourseRepository(inner)
    with caplog.at_level(logging.INFO, logger="studenthub.data"):
        assert repo.departments() == inner.departments()
        assert repo.courses_in("cs") == inner.courses_in("cs")
        assert repo.courses_in("art") is None
    assert caplog.messages == ["courses.departments()", "courses.courses_in('cs')",
                               "courses.courses_in('art')"]


def test_one_request_for_cs_courses_reads_the_data_seven_times(caplog):
    repo = LoggingCourseRepository(InMemoryCourseRepository(COURSES_DB))
    client = create_app(repo, InMemoryStudentRepository(STUDENTS_DB)).test_client()
    with caplog.at_level(logging.INFO, logger="studenthub.data"):
        assert client.get("/api/v1/courses?dept=cs").status_code == 200
    # 1 call for the list, and 2 more calls to find the name of each of the 3 prereqs
    calls = [r.getMessage() for r in caplog.records if r.name == "studenthub.data"]
    assert calls == ["courses.courses_in('cs')"] + ["courses.departments()", "courses.courses_in('cs')"] * 3
