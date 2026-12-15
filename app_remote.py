# app_remote.py - Composition Root שני: אותו חלון, אותו Presenter. ה-Model נמצא בצד השני של הרשת
#
# הרצה (שני טרמינלים):
#   1)  python server.py
#   2)  python app_remote.py
#
# השוו ל-app.py: השתנו רק השורות שיוצרות את ה-Model. MainWindow ו-CoursePresenter זהים.
import sys

import requests
from PyQt6.QtWidgets import QApplication, QMessageBox

from api_client import RemoteCartService, RemoteCourseService, fetch_students
from course_presenter import CoursePresenter
from gui_main import MainWindow

SERVER_URL = "http://127.0.0.1:5000"


def run_remote_app():
    app = QApplication(sys.argv)

    try:
        students = fetch_students(SERVER_URL)                       # גם הסטודנטים מגיעים מהשרת
    except requests.ConnectionError:
        QMessageBox.critical(None, "StudentHub", f"No server at {SERVER_URL}\nRun first:  python server.py")
        sys.exit(1)

    service = RemoteCourseService(SERVER_URL)                        # Model: Proxy לשרת
    cart = RemoteCartService(SERVER_URL)                             # Model: Proxy לשרת
    window = MainWindow()                                            # View: אותו קובץ ממעבדה 6
    window.setWindowTitle("StudentHub - Course Search (via HTTP)")
    presenter = CoursePresenter(window, service, cart, students)     # Presenter: אותו קובץ ממעבדה 6
    window.set_presenter(presenter)
    presenter.start()

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    run_remote_app()
