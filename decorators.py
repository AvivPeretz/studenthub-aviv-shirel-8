# decorators.py - Cross-Cutting Concerns: דברים שכל הנתיבים צריכים, ואף אחד מהם לא "שייך" לנתיב
#
# Decorator בפייתון = פונקציה שמקבלת פונקציה ומחזירה פונקציה חדשה שעוטפת אותה:
#     עושה משהו לפני -> קוראת למקורית (או לא!) -> עושה משהו אחרי
#
#     @log_request            זה בדיוק:   add_to_cart = log_request(add_to_cart)
#     def add_to_cart(...):
#
# זה אותו רעיון כמו תבנית Decorator של GoF: עוטף עם אותו "ממשק" (כאן: אותה חתימה), ומוסיף התנהגות.
import json
import logging
import math
import threading
import time
from collections import deque
from functools import wraps

from flask import jsonify, make_response, request

log = logging.getLogger("studenthub")


def log_request(view):
    """רושם ללוג: מתודה, נתיב, קוד סטטוס, וכמה זמן לקח. הנתיב עצמו לא יודע שזה קורה."""
    # 🐍 פייתון: הכוכביות.
    #    בהגדרה,  def wrapper(*args, **kwargs):  *args אוסף ארגומנטים לפי מיקום ל-tuple,
    #                                             **kwargs אוסף ארגומנטים עם שם ל-dict.
    #    בקריאה,  view(*args, **kwargs):          הפעולה ההפוכה: מפרק ומעביר הלאה, בדיוק כמו שהגיע.
    #    למה? ה-wrapper לא יודע אילו פרמטרים יש לנתיב שהוא עוטף (add_to_cart מקבל student_id,
    #    list_students לא מקבל כלום). אז הוא "תופס הכול" ו"מעביר הכול".
    #    דוגמה: Flask קורא wrapper(student_id="1")  ->  args == (), kwargs == {"student_id": "1"}
    #           ->  view(student_id="1")
    @wraps(view)    # בלי זה כל הנתיבים ייקראו "wrapper", ו-Flask יסרב לרשום שניים עם אותו שם
    def wrapper(*args, **kwargs):
        start = time.perf_counter()                         # 1. לפני
        response = make_response(view(*args, **kwargs))     # 2. המקורית. make_response: (body, 201) -> Response
        ms = (time.perf_counter() - start) * 1000           # 3. אחרי
        log.info("%s %s -> %s (%.1f ms)", request.method, request.full_path.rstrip("?"),
                 response.status_code, ms)
        return response
    return wrapper


def require_json(*fields):
    """Decorator עם פרמטרים: @require_json("course_id").

    שלוש קומות: require_json(fields) מחזירה decorator, שמקבל view ומחזיר wrapper.
    אם הגוף אינו אובייקט JSON עם כל השדות -> 400, והנתיב בכלל לא רץ.
    """
    # 🐍 פייתון: *fields בהגדרה אוסף את כל השדות שיגיעו ל-tuple:
    #        require_json("course_id")         ->  fields == ("course_id",)
    #        require_json("course_id", "qty")  ->  fields == ("course_id", "qty")
    #    שלוש קומות, וכל אחת "זוכרת" את מה שקיבלה (closure):
    #        require_json("course_id")   מחזירה decorator שזוכר את fields   (פעם אחת, כשמגדירים את הנתיב)
    #        decorator(add_to_cart)      מחזיר wrapper שזוכר את view         (מיד אחר כך)
    #        wrapper(student_id="1")     בודק את הגוף וקורא ל-view           (בכל בקשה)
    #    כלומר  @require_json("course_id")  שקול ל-  add_to_cart = require_json("course_id")(add_to_cart)
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            body = request.get_json(silent=True)    # silent: גוף שאינו JSON -> None, ולא חריגה
            # 🐍 any(... for field in fields): True אם לפחות שדה אחד חסר. נעצר בראשון שנמצא.
            #    {field: "..." for field in fields}: מילון לדוגמה, להודעת השגיאה.
            if not isinstance(body, dict) or any(field not in body for field in fields):
                example = json.dumps({field: "..." for field in fields})
                return jsonify({"error": f"Body must be JSON like {example}"}), 400
            return view(*args, **kwargs)
        return wrapper
    return decorator


def rate_limit(max_requests, window_seconds, clock=time.monotonic):
    """Allows max_requests per client (IP address) in every window of window_seconds.

    Over the limit: 429 with a JSON error and a Retry-After header, and the view does not run.
    The window is sliding: a request leaves the count window_seconds after it was sent.
    Blocked requests are not counted.
    The clock is injected, so tests can move the time without waiting.
    """
    def decorator(view):
        recent = {}                     # client address -> times of its last allowed requests
        lock = threading.Lock()         # Flask runs requests in different threads

        @wraps(view)
        def wrapper(*args, **kwargs):
            with lock:
                now = clock()
                # forget clients with no request in the last window, so the dict does not keep growing
                for client in [c for c, sent in recent.items() if now - sent[-1] >= window_seconds]:
                    del recent[client]
                times = recent.setdefault(request.remote_addr, deque())
                while times and now - times[0] >= window_seconds:
                    times.popleft()
                blocked = len(times) >= max_requests
                if blocked:
                    retry_after = math.ceil(window_seconds - (now - times[0]))
                else:
                    times.append(now)
            if blocked:
                error = f"Too many requests. Try again in {retry_after} seconds"
                return jsonify({"error": error}), 429, {"Retry-After": str(retry_after)}
            return view(*args, **kwargs)
        return wrapper
    return decorator
