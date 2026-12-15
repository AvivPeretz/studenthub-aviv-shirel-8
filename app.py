# app.py - Composition Root (שורש ההרכבה)
# המקום היחיד במערכת שמכיר את כל החלקים, יוצר אותם ומחבר ביניהם.
# Model ו-View לא מכירים זה את זה. ה-Presenter מכיר את שניהם, רק דרך מה שהזריקו לו.
import sys

from PyQt6.QtWidgets import QApplication

from data import COURSES_DB
from repositories import InMemoryCourseRepository
from services import CourseService
from student import Student
from cart_service import CartService
from course_presenter import CoursePresenter
from gui_main import MainWindow


def run_app():
    app = QApplication(sys.argv)

    service = CourseService(InMemoryCourseRepository(COURSES_DB))     # Model (מעבדה 8: דרך Repository)
    cart = CartService(service)                                      # Model (משתמש בקטלוג)
    students = {s.id: s for s in [
        Student("1", "Dana", "cs"),
        Student("2", "Yossi", "math"),
        Student("3", "Noa", "cs", is_excellent=True),
    ]}
    window = MainWindow()                                            # View
    presenter = CoursePresenter(window, service, cart, students)     # Presenter
    window.set_presenter(presenter)                                  # View ← Presenter (לדיווח)
    presenter.start()

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    run_app()
