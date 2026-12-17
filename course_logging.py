# course_logging.py - Decorator (GoF) for ICourseRepository (bonus)
#
# It has the same methods as the repository it wraps, so CourseService does not know it is there.
import logging

from repositories import ICourseRepository

log = logging.getLogger("studenthub.data")


class LoggingCourseRepository:
    """Wraps any ICourseRepository and writes every data call to the log."""

    def __init__(self, inner: ICourseRepository):
        self._inner = inner

    def departments(self) -> list[str]:
        log.info("courses.departments()")
        return self._inner.departments()

    def courses_in(self, dept: str) -> list[dict] | None:
        log.info("courses.courses_in(%r)", dept)
        return self._inner.courses_in(dept)
