from datetime import datetime
import os
from bson.errors import InvalidId
from bson.objectid import ObjectId
from dotenv import load_dotenv
from flask import Flask, redirect, render_template, request, url_for
from pymongo import MongoClient
from pymongo.errors import PyMongoError

# .env ဖိုင်ထဲက environment variable များကို အစောဆုံး load လုပ်ခြင်း
load_dotenv()

app = Flask(__name__)

# .env ထဲက MONGO_URI ကို ဖတ်ယူခြင်း
MONGO_URI = os.environ.get("MONGO_URI")
if not MONGO_URI:
  raise RuntimeError("MONGO_URI environment variable ကို မတွေ့ပါ။ .env ဖိုင်ကို စစ်ဆေးပါ။")

# MongoDB Atlas ချိတ်ဆက်ခြင်း
client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=10000)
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


@app.route("/messages")
def messages():
  search_q = request.args.get("q", "").strip()
  query = {}

  if search_q:
    query = {
        "$or": [
            {"username": {"$regex": search_q, "$options": "i"}},
            {"topic": {"$regex": search_q, "$options": "i"}},
            {"message": {"$regex": search_q, "$options": "i"}},
        ]
    }

  try:
    all_messages = list(contacts_col.find(query).sort("created_at", -1))
    # အဟောင်း document တွေမှာ status မရှိသေးရင် "Unread" လို့ default ယူစေရန်
    for msg in all_messages:
      if "status" not in msg:
        msg["status"] = "Unread"
    return render_template(
        "messages.html", messages=all_messages, search_q=search_q
    )
  except PyMongoError as e:
    return render_template(
        "messages.html",
        messages=[],
        search_q=search_q,
        error_msg=f"Data ဖတ်ယူ၍ မရပါ: {e}",
    )


@app.route("/status/<msg_id>", methods=["POST"])
def update_status(msg_id):
  new_status = request.form.get("status", "Unread").strip()
  allowed_statuses = ["Unread", "Read", "Replied"]
  if new_status in allowed_statuses:
    try:
      contacts_col.update_one(
          {"_id": ObjectId(msg_id)}, {"$set": {"status": new_status}}
      )
    except (InvalidId, PyMongoError) as e:
      print(f"Status ပြင်ရာတွင် အမှားဖြစ်ပွားပါသည်: {e}")
  return redirect(url_for("messages"))


@app.route("/edit/<msg_id>", methods=["GET", "POST"])
def edit_message(msg_id):
  try:
    msg = contacts_col.find_one({"_id": ObjectId(msg_id)})
  except InvalidId:
    msg = None

  if not msg:
    return redirect(url_for("messages"))

  if request.method == "POST":
    new_topic = request.form.get("topic", "").strip()
    new_message = request.form.get("message", "").strip()
    if new_message:
      try:
        contacts_col.update_one(
            {"_id": ObjectId(msg_id)},
            {"$set": {"topic": new_topic, "message": new_message}},
        )
        return redirect(url_for("messages"))
      except PyMongoError as e:
        print(f"Edit လုပ်ရာတွင် အမှားဖြစ်ပွားပါသည်: {e}")

  return render_template("edit_message.html", msg=msg)


@app.route("/delete/<msg_id>", methods=["POST"])
def delete_message(msg_id):
  try:
    contacts_col.delete_one({"_id": ObjectId(msg_id)})
  except (InvalidId, PyMongoError) as e:
    print(f"ဖျက်ရာတွင် အမှားဖြစ်ပွားပါသည်: {e}")
  return redirect(url_for("messages"))


if __name__ == "__main__":
  app.run(debug=True)