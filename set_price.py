# set_price.py - "מנהל המערכת" משנה מחיר ישירות ב-DB (בלי השרת, בלי API)
#
# הרצה (כשהשרת רץ, מכל טרמינל):   python C:\demo\lab8\set_price.py 101 80
# ואז מרעננים בדפדפן / ב-PyQt / באנדרואיד: המחיר החדש מופיע, בלי להפעיל את השרת מחדש.
# הנתונים כבר לא "חיים" בתוך התהליך של השרת. הם בקובץ studenthub.db.
import sqlite3
import sys
from pathlib import Path

course_id, new_price = sys.argv[1], float(sys.argv[2])
db = sqlite3.connect(Path(__file__).with_name("studenthub.db"))     # הקובץ שליד הסקריפט
with db:
    changed = db.execute("UPDATE courses SET price = ? WHERE id = ?", (new_price, course_id)).rowcount
db.close()
print(f"course {course_id}: price = {new_price}" if changed else f"course {course_id} not found")
