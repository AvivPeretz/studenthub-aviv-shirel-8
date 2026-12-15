# routes/catalog.py - הקונטרולרים של הקטלוג: מחלקות וקורסים
#
# Blueprint = "מיני-אפליקציה": קבוצת נתיבים שנרשמת לאפליקציה הראשית (create_app ב-server.py).
# catalog_routes(...) מקבלת את השירותים כפרמטרים (DI) ומחזירה Blueprint חדש.
# לכן אין כאן אף אובייקט גלובלי: כל create_app מקבל נתיבים שסגורים על השירותים שלו.
from dataclasses import asdict

from flask import Blueprint, jsonify, request

from catalog_service import CatalogService
from decorators import log_request
from repositories import IStudentRepository


def catalog_routes(catalog: CatalogService, students: IStudentRepository) -> Blueprint:
    # 🐍 פייתון: פונקציה בתוך פונקציה. הנתיבים שמוגדרים כאן "זוכרים" את catalog ו-students
    #    גם אחרי ש-catalog_routes סיימה לרוץ (closure). כך כל נתיב מכיר את השירותים שלו,
    #    בלי משתנה גלובלי. קריאה נוספת ל-catalog_routes = נתיבים חדשים, עם שירותים אחרים.
    bp = Blueprint("catalog", __name__)

    @bp.get("/departments")
    @log_request
    def list_departments():
        return jsonify(catalog.departments()), 200

    @bp.get("/courses")
    @log_request
    def list_courses():
        """GET /api/v1/courses?dept=cs&student=1   (student אופציונלי: מחיר אישי)"""
        # 1. קלט HTTP
        dept = request.args.get("dept")
        if not dept:
            return jsonify({"error": "Missing 'dept' query parameter"}), 400
        student_id = request.args.get("student")
        student = students.get(student_id) if student_id else None
        if student_id and student is None:
            return jsonify({"error": f"Student '{student_id}' not found"}), 404

        # 2. קריאה לשכבה העסקית. אין כאן תמחור!
        courses = catalog.price_list(dept, student)

        # 3. תשובת HTTP
        if courses is None:
            return jsonify({"error": f"Department '{dept}' not found"}), 404
        return jsonify([asdict(course) for course in courses]), 200   # 🐍 asdict: dataclass -> dict, ש-jsonify יודע להמיר

    return bp
