from datetime import datetime
from flask import Flask, render_template, request
from pymongo import MongoClient
from pymongo.errors import PyMongoError

app = Flask(__name__)

# <db_password> နေရာမှာ tutuadmin ရဲ့ password ကို အစားထိုးထည့်ပါ
MONGO_URI = "mongodb+srv://tutuadmin:vva3XeT4unaBAqhl@clustertutu.otgoyif.mongodb.net/?retryWrites=true&w=majority&appName=Clustertutu"
client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=10000)

# Database နဲ့ Collection နာမည် သတ်မှတ်ခြင်း
db = client["my_flask_db"]
contacts_col = db["contacts"]


@app.route("/")
def home():
  student_name = "Ei Ei"
  course_list = ["Python Basics", "Flask Web Development", "HTML & CSS"]
  return render_template(
      "index.html", user_name=student_name, courses=course_list
  )


@app.route("/about")
def about():
  return render_template("about.html")


@app.route("/contact", methods=["GET", "POST"])
def contact():
  submitted_data = None
  error_msg = None
  username = ""
  topic = "Python Basics"
  message = ""

  if request.method == "POST":
    username = request.form.get("username", "").strip()
    topic = request.form.get("topic", "General Inquiry").strip()
    message = request.form.get("message", "").strip()

    if not username or not message:
      error_msg = "အမည်နှင့် မက်ဆေ့ချ်ကို ဖြည့်စွက်ပါ။"
    else:
      doc = {
          "username": username,
          "topic": topic,
          "message": message,
          "created_at": datetime.now(),
      }
      try:
        contacts_col.insert_one(doc)
        submitted_data = doc
        username = ""
        message = ""
      except PyMongoError as e:
        error_msg = f"Database ထဲသို့ သိမ်းဆည်း၍ မရပါ: {e}"

  return render_template(
      "contact.html",
      submitted_data=submitted_data,
      error_msg=error_msg,
      username=username,
      topic=topic,
      message=message,
  )


if __name__ == "__main__":
  app.run(debug=True)