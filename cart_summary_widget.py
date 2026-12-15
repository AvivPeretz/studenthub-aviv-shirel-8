# cart_summary_widget.py - רכיב עצמאי שני: "סיכום העגלה"
# לא יודע מה זה קורס או סטודנט. מקבל מספר וסכום, ומצייר.
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel


class CartSummaryWidget(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("CartSummaryWidget { background: #16213b; border-radius: 8px; }"
                           "QLabel { color: white; font-weight: bold; padding: 4px 10px; }")
        self.label = QLabel()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 2, 4, 2)
        layout.addWidget(self.label)
        self.update_summary(0, "0.00")

    def update_summary(self, count: int, total: str):
        noun = "course" if count == 1 else "courses"
        self.label.setText(f"🛒  {count} {noun}  ·  {total}")
