from flask import Flask, render_template, request  # Web operations

app = Flask(__name__)
@app.route("/sendStatus", methods=["POST"])
def sendStatus():
  data = request.get_json()
  status = data["status"]
  print(status)