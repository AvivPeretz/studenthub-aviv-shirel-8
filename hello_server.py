# hello_server.py - השרת הראשון: פונקציה שאפשר לקרוא לה מכל מקום ברשת
#
# הרצה:   python hello_server.py
# בדפדפן: http://127.0.0.1:5000/hello?name=Dana
# בטרמינל: curl.exe -i "http://127.0.0.1:5000/hello?name=Dana"      (-i = להציג גם את הכותרות)
from flask import Flask, jsonify, request

app = Flask(__name__)


@app.route("/hello", methods=["GET"])          # Route: כתובת + מתודה  ->  פונקציה
def hello():
    name = request.args.get("name", "World")   # Query parameter: ?name=Dana
    return jsonify(message=f"Hello, {name}!"), 200     # גוף JSON + קוד סטטוס


if __name__ == "__main__":
    app.run(debug=True)     # debug: טעינה מחדש אוטומטית כששומרים את הקובץ
