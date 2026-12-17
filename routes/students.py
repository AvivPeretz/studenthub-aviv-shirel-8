# routes/students.py - הקונטרולרים של סטודנטים ושל העגלה שלהם
import time

from flask import Blueprint, jsonify, request

from cart_service import AddResult, CartService
from decorators import log_request, rate_limit, require_json
from repositories import IStudentRepository
from student import Student


def student_routes(cart: CartService, students: IStudentRepository, clock=time.monotonic) -> Blueprint:
    bp = Blueprint("students", __name__)

    def cart_json(student: Student) -> dict:
        items = cart.items(student)
        return {
            "student_id": student.id,
            "items": [{"course_id": i.course_id, "name": i.name, "final_price": i.final_price}
                      for i in items],
            "count": len(items),
            "total": cart.total(student),
        }

    @bp.get("/students")
    @log_request
    def list_students():
        return jsonify([
            {"id": s.id, "name": s.name, "department": s.department, "is_excellent": s.is_excellent}
            for s in students.all()
        ]), 200

    @bp.get("/students/<student_id>/cart")
    @log_request
    def get_cart(student_id):
        student = students.get(student_id)
        if student is None:
            return jsonify({"error": f"Student '{student_id}' not found"}), 404
        return jsonify(cart_json(student)), 200

    @bp.post("/students/<student_id>/cart/items")    # 4. (החיצוני) רושם את מה שמתחתיו כנתיב
    @log_request                                      # 3. מודד ורושם ללוג, גם תשובות 400 ו-429
    @rate_limit(5, 60, clock)                         # 2. counts every POST, also ones with a bad body
    @require_json("course_id")                        # 1. (הפנימי) בודק את הגוף לפני שהנתיב רץ
    def add_to_cart(student_id):
        """POST /api/v1/students/1/cart/items   עם גוף JSON: {"course_id": "101"}"""
        student = students.get(student_id)
        if student is None:
            return jsonify({"error": f"Student '{student_id}' not found"}), 404

        course_id = str(request.get_json()["course_id"])      # @require_json כבר בדק. אין כאן ולידציה

        result = cart.add(student, course_id)

        # AddResult -> שפה של HTTP. זה כן התפקיד של הקונטרולר.
        if result is AddResult.ADDED:
            location = f"/api/v1/students/{student.id}/cart"
            # 🐍 פייתון: {"result": ..., **cart_json(student)} = מילון חדש: "result", ואחריו כל המפתחות
            #    של העגלה (student_id, items, count, total). ** "שופך" מילון לתוך מילון.
            #    return עם שלושה ערכים (tuple): גוף, קוד סטטוס, כותרות. Flask מבין את הצורה הזו.
            return jsonify({"result": result.value, **cart_json(student)}), 201, {"Location": location}
        if result is AddResult.ALREADY_IN_CART:
            return jsonify({"result": result.value,
                            "error": f"Course '{course_id}' is already in the cart"}), 409
        return jsonify({"result": result.value,
                        "error": f"Course '{course_id}' not found"}), 404

    return bp
