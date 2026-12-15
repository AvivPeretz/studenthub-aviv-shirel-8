# course_card_widget.py - רכיב עצמאי (Component): "כרטיס קורס"
#
# הכרטיס יודע לצייר קורס אחד ולהודיע "לחצו עליי להוספה". זה הכול.
# הוא לא יודע מה זו עגלה, מי ה-Presenter, או מה קורה אחרי הלחיצה.
# לכן אפשר להשתמש בו בכל מסך, לבדוק אותו לבד, ולתת לצוות אחר לפתח אותו.
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from interfaces import CourseRow


class CourseCardWidget(QFrame):
    # Signal מותאם אישית: הכרטיס "משדר" את מזהה הקורס. מי שרוצה, מתחבר
    addClicked = pyqtSignal(str)

    def __init__(self, row: CourseRow, parent=None):
        super().__init__(parent)
        self.course_id = row.course_id
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setStyleSheet("CourseCardWidget { background: white; border: 1px solid #d0d5dd; border-radius: 8px; }")

        self.name_label = QLabel(f"<b>{row.name}</b>")
        self.name_label.setStyleSheet("font-size: 15px;")
        self.details_label = QLabel(f"ID {row.course_id}  ·  Prerequisites: {row.prereqs}")
        self.details_label.setStyleSheet("color: #5a6378;")

        if row.discounted:
            self.price_label = QLabel(f"<s>{row.price}</s>  <b>{row.final_price}</b>")
            self.price_label.setToolTip("Price after your personal discount")
        else:
            self.price_label = QLabel(f"<b>{row.final_price}</b>")

        self.add_button = QPushButton("Add to cart")
        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: #2e8b57;")

        text_col = QVBoxLayout()
        text_col.addWidget(self.name_label)
        text_col.addWidget(self.details_label)

        action_col = QVBoxLayout()
        action_col.addWidget(self.price_label)
        action_col.addWidget(self.add_button)
        action_col.addWidget(self.status_label)

        layout = QHBoxLayout(self)
        layout.addLayout(text_col, 1)        # הטקסט מקבל את המקום הפנוי
        layout.addLayout(action_col)

        # הלחיצה הפנימית (clicked) הופכת ל-Signal "עסקי" עם נתון: איזה קורס
        self.add_button.clicked.connect(lambda: self.addClicked.emit(self.course_id))

    def set_status(self, text: str):
        """מי שמחזיק את הכרטיס מעדכן אותו. הכרטיס לא מחליט מה לכתוב."""
        self.status_label.setText(text)
