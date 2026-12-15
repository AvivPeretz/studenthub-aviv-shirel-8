# main.py - ממשק שורת הפקודה (CLI)
# מעבדה 6: choose_pricing_strategy עברה ל-pricing_policy.py, כדי שגם ה-GUI וגם ה-CLI
# ישתמשו בה בלי שה-GUI יהיה תלוי בקובץ של ה-CLI.
from data import COURSES_DB
from repositories import InMemoryCourseRepository
from services import CourseService
from student import Student          # מייבאים את המחלקה, לא את המודול
from pricing_policy import choose_pricing_strategy   # מעבדה 6: עבר למודול משלו
from exporters import CsvExporter, HtmlExporter

def select_student(students: dict) -> Student:
    """בחירת הסטודנט המחובר (במקום מערכת התחברות אמיתית)."""
    print("Choose a student:")
    for key, s in students.items():
        print(f"  {key}) {s}")
    while True:
        choice = input("> ").strip()
        if choice in students:
            return students[choice]
        print("Invalid choice, try again.")


def main():
    # 1. שלב ההרכבה (Composition) - כאן יוצרים את כל האובייקטים
    service = CourseService(InMemoryCourseRepository(COURSES_DB))   # מעבדה 8: דרך Repository
    exporters = {"html": HtmlExporter(), "csv": CsvExporter()}
    students = {
        "1": Student("1", "Dana", "cs"),
        "2": Student("2", "Yossi", "math"),
        "3": Student("3", "Noa", "cs", is_excellent=True),
    }
    student = select_student(students)

    # 2. שלב הריצה (Execution)
    print("Welcome to the Course Search Engine")
    while True:
        dept = input("Enter department (cs/math) or 'q' to quit: ").strip().lower()

        if dept == "q":
            print("Goodbye!")
            break

        courses = service.find_courses_by_dept(dept)

        if courses is None:
            print(f"Error: Department '{dept}' not found.")
            continue

        print(f"--- Courses in '{dept}' ---")

        if not courses:
            print("No courses found.")
            continue

        # האסטרטגיה תלויה בסטודנט ובמחלקה בלבד, אז בוחרים אותה פעם אחת
        strategy = choose_pricing_strategy(student, dept)

        for course in courses:
            prereq_str = service.get_formatted_prereqs(course)
            final_price = service.calculate_price(strategy, course["price"])
            print(f"> ID: {course['id']}, Name: {course['name']}, "
                  f"Prereqs: {prereq_str}, Price: {final_price:.2f}")

        print("-" * (len(dept) + 18) + "\n")

        # ייצוא - Template Method
        fmt = input("Export report? (html/csv, Enter to skip): ").strip().lower()
        exporter = exporters.get(fmt)
        if exporter:
            print(exporter.export(courses))


if __name__ == "__main__":
    main()
