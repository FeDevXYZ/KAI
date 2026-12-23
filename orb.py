from flask import Flask, render_template, request  # Web operations

app = Flask(__name__)
status = ""
@app.route("/")
def main():
  return render_template("index.html")
@app.route("/sendStatus", methods=["POST"])
def sendStatus():
  global status
  data = request.get_json()
  status = data["status"]
  print(status)
  return "", 200
@app.route("/data")
def getStatus():
  return status, 200
@app.route("/removeStatus")
def removeStatus():
  global status
  status = "idle"
  return "", 200

if __name__ == "__main__":
  app.run(host="127.0.0.1", port=9002)