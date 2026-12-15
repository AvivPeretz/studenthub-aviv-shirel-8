# services.py
#
# מעבדה 8: CourseService כבר לא מכיר dict. הוא מקבל Repository (DI), ושואל אותו.
# ה-API הציבורי (get_departments, find_courses_by_dept, ...) לא השתנה,
# ולכן ה-Presenter, CartService והשרת לא יודעים שמשהו זז מתחתיהם.
from repositories import ICourseRepository
from strategies import IPricingStrategy


class CourseService:

    def __init__(self, repository: ICourseRepository):
        """
        המחלקה מקבלת את מקור הנתונים שלה מבחוץ.
        היא לא יודעת או דואגת מאיפה הוא הגיע (dict, SQLite, ...).
        """
        self._repo = repository

    def _get_course_details(self, course_id):
        """פונקציית עזר פנימית (private)"""
        for dept in self._repo.departments():
            for course in self._repo.courses_in(dept):
                if course["id"] == course_id:
                    return course["name"]
        return "Unknown Course"

    def get_departments(self):
        """רשימת המחלקות הקיימות, ממוינת. ה-View בונה ממנה את התפריט."""
        return sorted(self._repo.departments())

    def find_courses_by_dept(self, dept):
        return self._repo.courses_in(dept)      # None = מחלקה לא קיימת (אותו חוזה כמו קודם)

    def get_formatted_prereqs(self, course):
        prereq_names = []
        if course["prereqs"]:
            for prereq_id in course["prereqs"]:
                prereq_name = self._get_course_details(prereq_id)
                prereq_names.append(f"{prereq_name} ({prereq_id})")
        return ", ".join(prereq_names) if prereq_names else "None"

    def calculate_price(self, strategy: IPricingStrategy, base_price):
        return strategy.calculate_price(base_price)
