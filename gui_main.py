# gui_main.py - step-4: שני רכיבים, Presenter אחד
# מה השתנה מ-step-3?
#   ה-addClicked של כל כרטיס מחובר עכשיו: ה-View מעביר אותו ל-Presenter.
#   רכיב חדש, CartSummaryWidget, מציג את העגלה של הסטודנט הנבחר.
#   הכרטיסים וסיכום העגלה לא מכירים זה את זה. ה-Presenter מתאם ביניהם.
from PyQt6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QComboBox,
    QScrollArea,
)

from interfaces import CourseRow
from course_card_widget import CourseCardWidget
from cart_summary_widget import CartSummaryWidget


class MainWindow(QMainWindow):
    """מממש את ICourseView (בלי לרשת ממנו. ראו interfaces.py)."""

    def __init__(self):
        super().__init__()
        self.presenter = None
        self.setWindowTitle("StudentHub - Course Search")
        self.resize(720, 520)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)

        title = QLabel("Course Search")
        title.setStyleSheet("font-size: 20px; font-weight: bold;")
        main_layout.addWidget(title)

        self.student_combo = QComboBox()
        self.dept_combo = QComboBox()
        choose_row = QHBoxLayout()
        choose_row.addWidget(QLabel("Student:"))
        choose_row.addWidget(self.student_combo)
        choose_row.addSpacing(24)
        choose_row.addWidget(QLabel("Department:"))
        choose_row.addWidget(self.dept_combo)
        choose_row.addStretch()
        self.cart_summary = CartSummaryWidget()
        choose_row.addWidget(self.cart_summary)
        main_layout.addLayout(choose_row)

        # אזור גלילה, ובתוכו עמודה של כרטיסים
        self.cards_layout = QVBoxLayout()
        cards_container = QWidget()
        cards_container.setLayout(self.cards_layout)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background: #f3f5f8; }")
        scroll.setWidget(cards_container)
        main_layout.addWidget(scroll)
        self.cards = {}                              # course_id -> CourseCardWidget

        self.student_combo.currentIndexChanged.connect(self._report_selection_changed)
        self.dept_combo.currentIndexChanged.connect(self._report_selection_changed)

    def set_presenter(self, presenter):
        self.presenter = presenter

    # --- 3. מדווח. שורה אחת, בלי החלטות ---
    def _report_selection_changed(self, _index=None):
        if self.presenter:
            self.presenter.on_selection_changed()

    def _report_add_clicked(self, course_id: str):
        if self.presenter:
            self.presenter.on_add_clicked(course_id)

    # --- ICourseView: ה-Presenter ממלא את המסך ---
    def set_students(self, students):
        self.student_combo.blockSignals(True)       # בזמן מילוי, לא לדווח "שינוי בחירה"
        self.student_combo.clear()
        for student_id, label in students:
            self.student_combo.addItem(label, student_id)
        self.student_combo.blockSignals(False)

    def set_departments(self, departments):
        self.dept_combo.blockSignals(True)
        self.dept_combo.clear()
        self.dept_combo.addItems(departments)
        self.dept_combo.blockSignals(False)

    def show_courses(self, rows: list[CourseRow]):
        self._clear_cards()
        for row in rows:
            card = CourseCardWidget(row)
            self.cards_layout.addWidget(card)
            self.cards[row.course_id] = card
            card.addClicked.connect(self._report_add_clicked)   # step-4: יש מאזין
        self.cards_layout.addStretch()               # הכרטיסים נצמדים למעלה

    def _clear_cards(self):
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.setParent(None)               # מוציאים מהמסך מיד
                widget.deleteLater()                 # ו-Qt ישחרר מהזיכרון כשיתפנה
        self.cards = {}

    def show_status(self, text):
        self.statusBar().showMessage(text)

    def show_card_status(self, course_id, text):
        card = self.cards.get(course_id)
        if card:
            card.set_status(text)

    def show_cart_summary(self, count, total):
        self.cart_summary.update_summary(count, total)

    # --- ICourseView: ה-Presenter שואל מה נבחר ---
    def get_selected_student_id(self):
        return self.student_combo.currentData()

    def get_selected_department(self):
        return self.dept_combo.currentText()


if __name__ == "__main__":
    from app import run_app     # ההרצה עברה ל-app.py (Composition Root)
    run_app()
