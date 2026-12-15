# course_presenter.py - ה-P ב-MVP
# פייתון טהור: אין כאן אף import של PyQt. לכן אפשר לבדוק אותו ב-PyTest, בלי לפתוח חלון.
# step-4: ה-Presenter מתאם בין שני שירותים (קטלוג ועגלה) ושני רכיבים (כרטיסים וסיכום עגלה).
from cart_service import AddResult, CartService
from interfaces import CourseRow, ICourseView
from pricing_policy import choose_pricing_strategy
from services import CourseService
from student import Student

# מה המשתמש רואה לכל תוצאה. ה-Model מחזיר "מה קרה", ה-Presenter מחליט "מה אומרים"
CART_MESSAGES = {
    AddResult.ADDED: "Added to your cart",
    AddResult.ALREADY_IN_CART: "Already in your cart",
    AddResult.UNKNOWN_COURSE: "Course not found",
}


class CoursePresenter:
    def __init__(self, view: ICourseView, course_service: CourseService,
                 cart_service: CartService, students: dict[str, Student]):
        # כל התלויות מגיעות מבחוץ (DI). אפשר להזריק Mock במקום כל אחת מהן
        self.view = view
        self.service = course_service
        self.cart = cart_service
        self.students = students            # id -> Student

    def start(self):
        """ממלא את המסך בפעם הראשונה."""
        self.view.set_students([(s.id, self._student_label(s)) for s in self.students.values()])
        self.view.set_departments(self.service.get_departments())
        self.on_selection_changed()

    def on_selection_changed(self):
        """ה-View מדווח: 'המשתמש שינה בחירה'. מכאן הכול קורה כאן."""
        student = self._current_student()
        dept = self.view.get_selected_department()
        courses = self.service.find_courses_by_dept(dept) or []
        strategy = choose_pricing_strategy(student, dept)

        rows = []
        for course in courses:
            final_price = self.service.calculate_price(strategy, course["price"])
            rows.append(CourseRow(
                course_id=course["id"],
                name=course["name"],
                prereqs=self.service.get_formatted_prereqs(course),
                price=f"{course['price']:.2f}",
                final_price=f"{final_price:.2f}",
                discounted=final_price < course["price"],
            ))
        self.view.show_courses(rows)
        self.view.show_status(self._status_text(len(rows), dept, student))
        self._refresh_cart_summary(student)          # סטודנט אחר = עגלה אחרת

    def on_add_clicked(self, course_id: str):
        """כרטיס שידר addClicked, וה-View העביר לכאן."""
        student = self._current_student()
        result = self.cart.add(student, course_id)
        self.view.show_card_status(course_id, CART_MESSAGES[result])
        self._refresh_cart_summary(student)

    def _current_student(self) -> Student:
        return self.students[self.view.get_selected_student_id()]

    def _refresh_cart_summary(self, student: Student):
        count = len(self.cart.items(student))
        self.view.show_cart_summary(count, f"{self.cart.total(student):.2f}")

    # --- לוגיקת תצוגה (Presentation Logic): גם היא נבדקת ---
    @staticmethod
    def _student_label(s: Student) -> str:
        return f"{s.name} ({s.department}{', excellent' if s.is_excellent else ''})"

    @staticmethod
    def _status_text(count: int, dept: str, student: Student) -> str:
        if count == 0:
            return f"No courses in '{dept}' yet"
        noun = "course" if count == 1 else "courses"
        return f"{count} {noun} in '{dept}' - prices for {student.name}"
