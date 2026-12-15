# pricing_policy.py - איזו הנחה מגיעה לסטודנט על קורס? (מעבדה 6: עבר לכאן מ-main.py)
# זו החלטה עסקית, ולכן היא לא שייכת לא ל-CLI ולא ל-GUI.
from strategies import (
    IPricingStrategy,
    DefaultStrategy,
    FixedDiscountStrategy,
    PercentageDiscountStrategy,
)
from student import Student


def choose_pricing_strategy(student: Student, course_dept: str) -> IPricingStrategy:
    if student.is_excellent:
        return PercentageDiscountStrategy(25)
    if student.department == "cs" and course_dept == "cs":
        return PercentageDiscountStrategy(10)
    if student.department == "math" and course_dept == "math":
        return FixedDiscountStrategy(20)
    return DefaultStrategy()
