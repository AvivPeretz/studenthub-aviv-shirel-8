# StudentHub: Course Search API (Flask, בשכבות) + PyQt client

נקודת ההתחלה של **תרגיל 8** (הנדסת פיתוח מערכות, אריאל תשפ"ז).
זה הקוד שבו סיימנו את מעבדה 8. השרת מחולק לשכבות (Routes, Services, Repositories), הכול מורכב ב-`create_app` (Composition Root), והקורסים נשמרים ב-SQLite.

## הרצה
```bash
uv venv
.venv\Scripts\activate        # Windows  (Linux/Mac: source .venv/bin/activate)
uv pip install -r requirements.txt
pytest -q                      # 95 passed

python server.py               # טרמינל 1: השרת, על http://127.0.0.1:5000 (יוצר studenthub.db)
python app_remote.py           # טרמינל 2: המסך, מול השרת
python set_price.py 101 80     # טרמינל 3: משנה מחיר ישירות ב-DB
```

## ה-API (לא השתנה ממעבדה 7)
| מתודה ונתיב | תשובות |
|---|---|
| `GET /api/v1/departments` | 200 |
| `GET /api/v1/students` | 200 |
| `GET /api/v1/courses?dept=cs&student=1` | 200 · 400 · 404 |
| `GET /api/v1/students/<id>/cart` | 200 · 404 |
| `POST /api/v1/students/<id>/cart/items` + `{"course_id": "101"}` | 201 · 409 · 404 · 400 |

## מבנה
| שכבה | קבצים | אחריות |
|---|---|---|
| Composition Root | `server.py` (`create_app` ו-`__main__`) | **המקום היחיד** שיוצר אובייקטים ומחבר ביניהם |
| Presentation | `routes/catalog.py`, `routes/students.py` | Blueprints: קלט HTTP, קריאה לשירות, תשובת JSON. בלי לוגיקה עסקית |
| Cross-Cutting | `decorators.py` | `@log_request`, `@require_json(...)` |
| Business | `catalog_service.py`, `cart_service.py`, `services.py`, `pricing_policy.py`, `strategies.py` | תמחור, עגלה, כללים. בלי Flask |
| Data Access | `repositories.py` (חוזים + InMemory), `sqlite_repository.py` | איפה הנתונים שמורים |
| לקוח PyQt | `app_remote.py`, `api_client.py`, `gui_main.py`, `course_presenter.py`, ... | ממעבדות 6–7, ללא שינוי |
| בדיקות | `test_repositories.py` (בדיקות חוזה), `test_server.py`, `test_decorators.py`, ... | |

## 🐍 פינת פייתון
בקוד יש הערות שמתחילות ב-`🐍 פייתון`. הן מסבירות תחביר שאולי עוד לא פגשתם: `{**course, ...}` (העתקת מילון), `*args, **kwargs`, פונקציה בתוך פונקציה (closure), Decorator עם פרמטרים, `@dataclass`, `with` ו-`@contextmanager`. מומלץ לקרוא אותן לפני שמתחילים. חיפוש ב-VS Code: Ctrl+Shift+F, ‏`🐍`.

| קובץ | מה מוסבר |
|---|---|
| `repositories.py` | `Protocol`, רמזי טיפוס, עותק "רדוד" מול עותק מלא, dict comprehension, `.get` |
| `catalog_service.py` | `@dataclass(frozen=True)`, `x if cond else y`, list comprehension |
| `routes/catalog.py`, `routes/students.py` | closure (Blueprint factory), `asdict`, `**` בתוך מילון |
| `decorators.py` | `*args, **kwargs`, `*fields`, שלוש הקומות של Decorator עם פרמטרים, `any(...)` |
| `sqlite_repository.py` | `with` ו-`@contextmanager`, `(dept,)`, `enumerate`, `@staticmethod` |

## הכללים
1. **אובייקטים נוצרים רק ב-Composition Root** (`create_app` או `__main__`). אין משתנים גלובליים של שירותים, ואין `monkeypatch` על קוד שלנו.
2. **כל שכבה מדברת רק עם השכבה שמתחתיה**, דרך חוזה (Protocol). שירות לא מייבא את Flask. Route לא כותב SQL.
3. **מימוש חדש של Repository נכנס לבדיקות החוזה** (`params=[...]`), ועובר את **אותן** בדיקות.
4. לא משנים בדיקות קיימות כדי "לעבור".

## מה עושים בתרגיל
- **STU-801**: העגלה נשמרת ב-DB, ושורדת הפעלה מחדש של השרת
- **STU-802**: Decorator חדש, `@rate_limit`, עם שעון מוזרק

הפרטים בקובץ התרגיל.
