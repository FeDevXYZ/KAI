
import threading
import sys
import time
import socket
from flask import Flask, render_template, request  # Web operations
import os
from PyQt6.QtCore import Qt, QUrl, pyqtSignal, QObject, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QColor
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWidgets import QApplication, QWidget

class Bridge(QObject):
  openRequested = pyqtSignal()
  closeRequested = pyqtSignal()

bridge = Bridge()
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
@app.route("/open")
def openWindow():
  bridge.openRequested.emit()
  return "", 200
@app.route("/close")
def closeWindow():
  bridge.closeRequested.emit()
  time.sleep(1.5)
  return "", 200
def runFlask():
  app.run(host="127.0.0.1", port=9002)

animation = None
def openOrb():
  global animation
  orb.show()
  animation = QPropertyAnimation(orb, b"windowOpacity")
  animation.setDuration(250)
  animation.setStartValue(0.0)
  animation.setEndValue(1.0)
  animation.setEasingCurve(QEasingCurve.Type.InOutQuad)
  animation.start()
def closeOrb():
  global animation
  animation = QPropertyAnimation(orb, b"windowOpacity")
  animation.setDuration(250)
  animation.setStartValue(orb.windowOpacity())
  animation.setEndValue(0.0)
  animation.setEasingCurve(QEasingCurve.Type.InOutQuad)
  animation.finished.connect(orb.hide)
  animation.start()
os.environ["QT_QPA_PLATFORM"] = "xcb"
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--disable-gpu --enable-transparent-visuals"
os.environ["QT_QUICK_BACKEND"] = "software"
orbapp = QApplication(sys.argv)
orbapp.setApplicationName("orb-overlay")

orb = QWebEngineView()
orb.setWindowFlags(
    Qt.WindowType.FramelessWindowHint
    | Qt.WindowType.WindowStaysOnTopHint
    | Qt.WindowType.Tool
)
orb.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
orb.setStyleSheet("background: transparent;")
orb.page().setBackgroundColor(QColor(0, 0, 0, 0))
orb.resize(300, 360)

geo = orbapp.primaryScreen().availableGeometry()
x = geo.left()
y = geo.top() + geo.height() - orb.height()
orb.move(x, y)
bridge.openRequested.connect(openOrb)
bridge.closeRequested.connect(closeOrb)
if __name__ == "__main__":
  threading.Thread(target=runFlask, daemon=True).start()
  for _ in range(50):
    try:
      socket.create_connection(("127.0.0.1", 9002), timeout=0.1).close()
      break
    except OSError:
      time.sleep(0.1)
  orb.load(QUrl("http://127.0.0.1:9002/"))
  sys.exit(orbapp.exec())
