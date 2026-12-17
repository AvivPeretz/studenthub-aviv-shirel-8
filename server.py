# server.py - StudentHub כשירות רשת (Flask), מחולק לשכבות
#
#   Presentation (Controllers) = routes/catalog.py, routes/students.py     <- HTTP פנימה ו-JSON החוצה
#   Business     (Services)    = catalog_service.py, cart_service.py, services.py, pricing_policy.py
#   Data Access  (Repositories)= repositories.py, sqlite_repository.py
#
# כל שכבה מכירה רק את השכבה שמתחתיה, ומקבלת אותה מבחוץ (DI).
# ומי מחבר את כולן? create_app. זה ה-Composition Root של השרת: המקום היחיד שקורא ל-"new".
#
# הרצה:  python server.py      ואז בדפדפן: http://127.0.0.1:5000/api/v1/courses?dept=cs&student=1
import logging
import time

from flask import Flask

from cart_service import CartService
from catalog_service import CatalogService
from data import COURSES_DB, STUDENTS_DB
from repositories import ICourseRepository, InMemoryCourseRepository, InMemoryStudentRepository, IStudentRepository
from routes.catalog import catalog_routes
from routes.students import student_routes
from services import CourseService
from sqlite_repository import SqliteCourseRepository


def create_app(course_repo: ICourseRepository, student_repo: IStudentRepository,
               clock=time.monotonic) -> Flask:
    """App Factory + Composition Root.

    מקבל את מקורות הנתונים (Repositories) מבחוץ, בונה את השירותים, ומחבר אותם לנתיבים.
    כל קריאה מחזירה אפליקציה חדשה, עם אובייקטים חדשים. אין משתנים גלובליים.
    """
    courses = CourseService(course_repo)
    catalog = CatalogService(courses)
    cart = CartService(courses)                         # עגלה אחת לאפליקציה הזו, לא לכל המודול

    app = Flask(__name__)
    app.register_blueprint(catalog_routes(catalog, student_repo), url_prefix="/api/v1")
    app.register_blueprint(student_routes(cart, student_repo, clock), url_prefix="/api/v1")
    return app


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")   # step-3: @log_request
    # כאן, ורק כאן, מחליטים מאיפה מגיעים הנתונים "באמת"
    # step-4: הקורסים עברו ל-SQLite. זה השינוי היחיד במערכת (היה: InMemoryCourseRepository(COURSES_DB))
    courses = SqliteCourseRepository("studenthub.db")
    courses.seed(COURSES_DB)                                    # רק בהרצה הראשונה (DB ריק)
    app = create_app(courses, InMemoryStudentRepository(STUDENTS_DB))
    app.run(debug=True)
