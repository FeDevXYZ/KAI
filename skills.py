# Managing
import datetime
import os
import sys
import subprocess
import queue
import threading

import requests
import time     # Wait funs
# Data
import csv
import shutil
from glob import glob
from xdg.DesktopEntry import DesktopEntry
import webbrowser
# Machine Learning and comparisons
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from thefuzz import fuzz
import asyncio
from pathlib import Path
# Audio
import edge_tts
import pygame

# Environment for child processes. The PyInstaller build points LD_LIBRARY_PATH to its own bundled libraries
# (e.g. an older libreadline), which breaks system programs (sh, clear, apps...) started from KAI.
# PyInstaller keeps the original value in LD_LIBRARY_PATH_ORIG: put it back for the children.
def cleanEnv():
  env = os.environ.copy()
  if getattr(sys, "frozen", False):
    original = env.pop("LD_LIBRARY_PATH_ORIG", None)
    if original is None:
      env.pop("LD_LIBRARY_PATH", None)
    else:
      env["LD_LIBRARY_PATH"] = original
  return env

class bcolors:
  HEADER = '\033[95m'
  OKBLUE = '\033[94m'
  OKCYAN = '\033[96m'
  OKGREEN = '\033[92m'
  WARNING = '\033[93m'
  FAIL = '\033[91m'
  ENDC = '\033[0m'
  BOLD = '\033[1m'
  UNDERLINE = '\033[4m'
  TIP = '\033[38;2;190;160;95m'

sentences = []
intents = []
model = ""
message = ""
mode = ""
messages = queue.Queue()
RESOURCE_DIR = Path(__file__).resolve().parent

# Get data and fit model
def modelInit():
  global model
  model = Pipeline([
    ("tfidf", TfidfVectorizer()),
    ("classifier", LogisticRegression())
  ])
  # Save sentences and intents to respective lists
  with (RESOURCE_DIR / "data.csv").open("r") as file:
    reader = csv.DictReader(file)
    for row in reader:
      sentences.append(row["sentence"])
      intents.append(row["intent"])

  model.fit(sentences, intents) # Train the model
# Mother function where all the skills will be initialized
def skillsInit():
  init_appSkill()
  init_mediaSkill()
# Other functions
def fuzzMatch(parameter, matches, operation=""):
  if not operation or operation != "complete":
    words = parameter.lower().split()
    chunks = []
    scores = []
    for n in (1,2,3):
      for i in range(len(words)-n+1):
        chunks.append(" ".join(words[i:i+n]))
    for a in matches:
      matches_params = [a.lower()]
      for params in matches_params:
        for chunk in chunks:
          score = fuzz.token_set_ratio(a, chunk)
          scores.append({"match": params, "score": score})
    scores_sort = sorted(scores, reverse=True ,key=lambda d: d['score'])
    return {
      "matches": scores,
      "sorted": scores_sort
    }
  else:
    scores = []
    for m in matches:
      score = fuzz.token_set_ratio(parameter.lower().split(), m.lower().split())
      scores.append({"match": parameter.lower().split(), "score":score})
    scores_sort = sorted(scores, reverse=True, key=lambda d: d['score'])
    return {
      "matches": scores,
      "sorted": scores_sort
    }
AUDIO_FILE = "file.mp3"
sounds = {
  "startup": str(RESOURCE_DIR / "sounds" / "startup.mp3"),
  "recording": str(RESOURCE_DIR / "sounds" / "recording.mp3"),
  "error": str(RESOURCE_DIR / "sounds" / "error.mp3"),
  "success": str(RESOURCE_DIR / "sounds" / "success.mp3")
}
listening = False
think = False
def pygameInit():
  pygame.mixer.pre_init(44100, -16, 2, 1024)
  pygame.init()
  pygame.mixer.init()
def kplay(sentence, audio="idle", wait=False):
  asyncio.run(_kplay(sentence, audio, wait))
async def _kplay(sentence, audio, wait):
  global listening, think
  if audio:
    for s in sounds:
      if audio == s:
        pygame.mixer.music.load(sounds.get(audio))
        pygame.mixer.music.play()
  if audio == "recording":
    audio = "listening"
  elif audio == "success":
    audio = "yes"
  elif audio == "error":
    audio = "no"
  if audio == "listening":
    listening = True
  elif audio == "think":
    think = True
  else:
    listening = False
    think = False
  if listening == True:
    requests.post("http://127.0.0.1:9002/sendStatus", json={"status": "remove-listening"})
  if think == True:
    requests.post("http://127.0.0.1:9002/sendStatus", json={"status": "remove-think"})
  requests.post("http://127.0.0.1:9002/sendStatus", json={"status": audio})
  if sentence:
    result = edge_tts.Communicate(sentence, "en-CA-LiamNeural")
    await result.save(AUDIO_FILE)
  else:
    return
  if wait:
    while pygame.mixer.music.get_busy():
      time.sleep(0.1)
  if sentence:
    pygame.mixer.music.load(AUDIO_FILE)
    pygame.mixer.music.play()
  while pygame.mixer.music.get_busy():
    time.sleep(0.1)
def Kinput(question):
  if mode == "manual":
    return input(question).strip()
  print(question, end="", flush=True)
  proc = subprocess.check_output(["pactl", "get-sink-volume", "@DEFAULT_SINK@"], text=True, env=cleanEnv())
  volume = None
  for word in proc.split():
    if word.endswith("%"):
      volume = int(word[:-1])
      break
  if 0 < volume <= 100:
    subprocess.Popen(
      ["pactl", "set-sink-volume", "@DEFAULT_SINK@", "40%"],
      stdout=subprocess.DEVNULL,
      stderr=subprocess.DEVNULL, start_new_session=True, env=cleanEnv())
  while True:
    requests.get("http://127.0.0.1:9001/requestAudio/")
    kplay("", "listening")
    time.sleep(0.5)
    event, content = messages.get()
    if event == "TEXT":
      if content == "EMPTY":
        continue
      kplay("", "remove-listening")
      time.sleep(0.1)
      kplay("", "remove-think")
      if 0 < volume <= 100:
        subprocess.Popen(
          ["pactl", "set-sink-volume", "@DEFAULT_SINK@", str(volume)+"%"],
          stdout=subprocess.DEVNULL,
          stderr=subprocess.DEVNULL, start_new_session=True, env=cleanEnv())
      answer = content.strip()
      print(answer)
      return answer
def saveMode(Intent=0,Mode="",Message=""):
  global mode, message
  if Intent == 1:
    mode = Mode
  if Intent == 2:
    message = Message
    messages.put(("TEXT", Message))
# ACTION CHOOSER - SKILL ROUTER
def actionChooser(prompt):
  answer = None

  ml_prediction = model.predict([prompt]) # Asks ML model what he thinks
  ml_confidence = round(model.predict_proba([prompt]).max(), 2) # Asks ML model the confidence of prediction
  print(f"DEBUG ! The ML model prediction is {ml_prediction}, with a confidence of {ml_confidence}%.")
  print(f"DEBUG ! {bcolors.WARNING}You wrote '{prompt}'{bcolors.ENDC}")
  if ml_confidence < 0.60:
    print(f"{bcolors.WARNING}I didn't understand.{bcolors.ENDC}")
    kplay("I didn't understand.", "error", True)
    time.sleep(2)
    return False
  if ml_prediction == ["open_app"] or ml_prediction == ["close_app"]: # Route to skill
    while True:
      if not answer:
        outcome = appSkill(prompt, ml_prediction)
      else:
        outcome = appSkill(answer, ml_prediction)
      if outcome == True:
        return True
      elif outcome == "missing APP":
        message = "I couldn't find that app. What app do you want to open?" if ml_prediction == ["open_app"] else "I couldn't find that app, what app do you want to close?"
        cancelWords = ["cancel", "cancel it", "cancel that", "nevermind", "never mind",
                        "stop", "abort", "quit", "exit", "forget it",
                        "forget about it", "no thanks", "nothing", "leave it", "drop it",
                        "dismiss", "skip", "go back", "don't do it", "not now"]
        print(f"{bcolors.WARNING}{message}{bcolors.ENDC}")
        print(f"{bcolors.TIP}Say 'Cancel.' or 'Nevermind.' and KAI will cancel the operation. {bcolors.ENDC}") # DEV NOTE: Fit another ML model with casual interactions for cases like these
        kplay(message, "error", True)
        answer = Kinput("")
        if fuzzMatch(answer, cancelWords)["sorted"][0]["score"] > 80:
          print(f"{bcolors.WARNING}Cancelling operation.{bcolors.ENDC}")
          kplay("Cancelling operation.")
          return True
      else:
        print(f"DEBUG ! {bcolors.WARNING}Unknown error.{bcolors.ENDC}")
        return False
  elif ml_prediction == ["media_control"]:
    while True:
      if not answer:
        outcome = mediaSkill(prompt)
      else:
        outcome = mediaSkill(prompt)
      if outcome == True:
        return True
      else:
        print(f"DEBUG ! {bcolors.WARNING}Unknown error.{bcolors.ENDC}")
        return False
  elif ml_prediction == ["timer"]:
    while True:
      if not answer:
        outcome = timeSkill(prompt)
      else:
        outcome = timeSkill(prompt)
      if outcome == True:
        return True
      else:
        print(f"DEBUG ! {bcolors.WARNING}Unknown error.{bcolors.ENDC}")
        return False
  print(f"No behaviour found to '{ml_prediction}' prediction")
  return False
  # will add elif for every other skill


# SKILLS Behaviors
# Finds app - alias - executable data and saves to app.csv
apps = []
def indexApps():
  websites = [
    {"name": "Google", "website": "https://www.google.com"},
    {"name": "YouTube", "website": "https://www.youtube.com"},
    {"name": "Instagram", "website": "https://www.instagram.com"},
    {"name": "Facebook", "website": "https://www.facebook.com"},
    {"name": "TikTok", "website": "https://www.tiktok.com"},
    {"name": "X", "website": "https://x.com"},
    {"name": "Reddit", "website": "https://www.reddit.com"},
    {"name": "Discord", "website": "https://discord.com/app"},
    {"name": "Twitch", "website": "https://www.twitch.tv"},
    {"name": "Spotify", "website": "https://open.spotify.com"},
    {"name": "Netflix", "website": "https://www.netflix.com"},
    {"name": "Prime Video", "website": "https://www.primevideo.com"},
    {"name": "Disney Plus", "website": "https://www.disneyplus.com"},
    {"name": "GitHub", "website": "https://github.com"},
    {"name": "GitLab", "website": "https://gitlab.com"},
    {"name": "Stack Overflow", "website": "https://stackoverflow.com"},
    {"name": "ChatGPT", "website": "https://chatgpt.com"},
    {"name": "Claude", "website": "https://claude.ai"},
    {"name": "Gemini", "website": "https://gemini.google.com"},
    {"name": "Perplexity", "website": "https://www.perplexity.ai"},
    {"name": "Google Drive", "website": "https://drive.google.com"},
    {"name": "Google Docs", "website": "https://docs.google.com"},
    {"name": "Google Sheets", "website": "https://sheets.google.com"},
    {"name": "Google Slides", "website": "https://slides.google.com"},
    {"name": "Google Maps", "website": "https://maps.google.com"},
    {"name": "Google Translate", "website": "https://translate.google.com"},
    {"name": "Gmail", "website": "https://mail.google.com"},
    {"name": "Outlook", "website": "https://outlook.live.com"},
    {"name": "OneDrive", "website": "https://onedrive.live.com"},
    {"name": "Microsoft 365", "website": "https://www.microsoft365.com"},
    {"name": "Notion", "website": "https://www.notion.so"},
    {"name": "Trello", "website": "https://trello.com"},
    {"name": "Canva", "website": "https://www.canva.com"},
    {"name": "Figma", "website": "https://www.figma.com"},
    {"name": "Pinterest", "website": "https://www.pinterest.com"},
    {"name": "Amazon", "website": "https://www.amazon.it"},
    {"name": "eBay", "website": "https://www.ebay.it"},
    {"name": "AliExpress", "website": "https://www.aliexpress.com"},
    {"name": "Wikipedia", "website": "https://www.wikipedia.org"},
    {"name": "Twitch", "website": "https://www.twitch.tv"},
    {"name": "Steam", "website": "https://store.steampowered.com"},
    {"name": "Epic Games", "website": "https://store.epicgames.com"},
    {"name": "PlayStation", "website": "https://www.playstation.com"},
    {"name": "Minecraft", "website": "https://www.minecraft.net"},
    {"name": "CodePen", "website": "https://codepen.io"},
    {"name": "Replit", "website": "https://replit.com"},
    {"name": "W3Schools", "website": "https://www.w3schools.com"},
    {"name": "MDN", "website": "https://developer.mozilla.org"},
    {"name": "Arduino", "website": "https://www.arduino.cc"},
    {"name": "Hack Club", "website": "https://hackclub.com"},
    {"name": "Speedtest", "website": "https://www.speedtest.net"},
    {"name": "Cloudflare", "website": "https://www.cloudflare.com"},
    {"name": "Booking", "website": "https://www.booking.com"},
    {"name": "Tripadvisor", "website": "https://www.tripadvisor.it"},
    {"name": "Weather", "website": "https://weather.com"},
    {"name": "Il Meteo", "website": "https://www.ilmeteo.it"},
    {"name": "Ansa", "website": "https://www.ansa.it"},
    {"name": "RaiPlay", "website": "https://www.raiplay.it"},
    {"name": "Mediaset Infinity", "website": "https://mediasetinfinity.mediaset.it"}
  ]
  with open("app.csv", "w", newline="") as file:
    w = csv.writer(file)
    w.writerow(["app", "alias", "executable"])
    for path in glob("/usr/share/applications/*.desktop"):
      e = DesktopEntry(path)
      if e.getType() == "Application" and not e.getNoDisplay() and not e.getHidden():
        w.writerow([e.getName(), e.getGenericName(), e.getExec()])
    for web in websites:
      w.writerow([web["name"], "website", web["website"]])
# App parser init - Saves app/aliases names contained in app.csv in memory
def init_appSkill():
  with open("app.csv", "r") as file:
    reader = csv.DictReader(file)
    for row in reader:
      webApp = False
      if row['alias'] == "website":
        webApp = True
      apps.append({"app": row['app'], "alias": row["alias"], "executable": row["executable"], "isWebApp": webApp})
# Opens and closes apps      Needs indexApps() and init_appSkill() called before
def appSkill(intent, prediction):
  s_matches = []
  for a in apps:
    names = [a["app"]]
    for x in a["alias"].split(","):
      if x.strip():
        names.append(x.strip())
    result = fuzzMatch(intent, names)["sorted"]
    best = result[0]["score"] if result else 0
    s_matches.append({"app": a["app"], "exec": a["executable"], "score": best, "isWebApp": a["isWebApp"]})
  unique = {}
  for m in s_matches:
    if m["exec"] not in unique or m["score"] > unique[m["exec"]]["score"]:
      unique[m["exec"]] = m
  scores = sorted(unique.values(), key=lambda d: d["score"], reverse=True)[:3]
  if not scores or scores[0]["score"] < 80:
    return "missing APP"
  if len(scores) > 1 and scores[0]["score"] - scores[1]["score"] < 10:
    web = ("http://", "https://")
    first_web = scores[0]["exec"].startswith(web)
    second_web = scores[1]["exec"].startswith(web)
    name0 = scores[0]["app"].split(" (")[0].lower()
    name1 = scores[1]["app"].split(" (")[0].lower()
    if name0 == name1 and first_web != second_web:
      scores = [scores[1] if first_web else scores[0]]
  opose = "open" if prediction == ["open_app"] else "close"
  if len(scores) > 1 and scores[0]["score"] - scores[1]["score"] < 10:
    while True:
      conflApps = [scores[0]["app"], scores[1]["app"]]
      print(f"{bcolors.WARNING}What app do you want to {opose}?\n1. {scores[0]['app']}\n2. {scores[1]['app']}{bcolors.ENDC}\n", end="", flush=True)
      kplay(f"What app do you want to {opose}? {scores[0]['app']} or {scores[1]['app']}?", "think")
      answer = Kinput("")
      fuzz = fuzzMatch(answer, conflApps)["sorted"]
      if not fuzz or fuzz[0]["score"] < 70:
        continue
      if len(fuzz) > 1 and fuzz[0]["score"] - fuzz[1]["score"] < 10:
        continue
      selected = fuzz[0]["match"]
      for a in apps:
        if a["app"].lower() == selected:
          scores[0] = {
            "app": a["app"],
            "exec": a["executable"],
            "score": fuzz[0]["score"],
            "isWebApp": a["isWebApp"]
          }
          break
      break
  executable = scores[0]["exec"].split()[0]
  appname = scores[0]["app"]
  isWebApp = scores[0]["isWebApp"]
  # Choose sub-function
  if prediction == ["open_app"]:
    kplay(f"I'm opening {appname}", "success", True)
    if openApplication(executable, isWebApp):
      return True
    return False
  elif prediction == ["close_app"]:
    if not isWebApp:
      kplay(f"I'm closing {appname}", "success", True)
      if closeApplication(executable):
        return True
    return False
  raise ValueError(f"appSkill was called, but prediction isn't the in the handled list. \n\n Prediction: {prediction} \n with prompt: {intent}. Report as an issue on Github.")
# Subfunction of appSkill - Opens passed app
def openApplication(app, isWebApp):
  if not isWebApp:
    if shutil.which(app) is None:
      print(
        f"{bcolors.TIP}'{app}' not found. This is an error in the code: report it as an issue on Github.{bcolors.ENDC}")
      return False
    subprocess.Popen([app], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True,
                     env=cleanEnv())
    print(f"{bcolors.TIP}{app} opened.{bcolors.ENDC}")
    return True
  else:
    webbrowser.open(app)
    return True
# Subfunction of appSkill - Closes passed app
def closeApplication(app):
  if shutil.which(app) is None:
    print(
      f"{bcolors.TIP}'{app}' not found. This is an error in the code: report it as an issue on Github.{bcolors.ENDC}")
    kplay("An error occurred. Please report this on Github.", "error", True)
    return False
  subprocess.run(["pkill", "-TERM", "-f", app], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
  print(f"{bcolors.TIP}{app} closed.{bcolors.ENDC}")
  return True


def init_mediaSkill():
  ppactl = True
  pplayctl = True
  if shutil.which("pactl") is None:
    ppactl = False
  if shutil.which("playerctl") is None:
    pplayctl = False
  if not ppactl and not pplayctl:
    raise ModuleNotFoundError(1, f"Services 'pactl' and 'playerctl' not found. Install them and retry. If issue persist, open an issue on Github")
  if not ppactl and pplayctl:
    raise ModuleNotFoundError(1, f"Service 'pactl' not found. Install it and retry. If issue persist, open an issue on Github")
  if ppactl and not pplayctl:
    raise ModuleNotFoundError(1, f"Service 'playerctl' not found. Install it and retry. If issue persist, open an issue on Github")
def mediaSkill(intent):
  scores = []
  play = ["play the music", "please play some music", "can you resume the song", "could you continue playing the music",
          "I want to resume the music", "unpause the song", "start playing the music"]
  stop = ["pause the music", "please pause the song","can you pause the track","could you stop the music",
          "I want to pause the playback","hold the music for a second","stop playing the song"]
  next = ["skip this song", "play the next track", "can you skip to the next song", "please go to the next track",
          "I want to hear the next song", "next song please"]
  previous = ["go back to the previous song", "play the previous track", "can you go back a song",
              "please play the last song", "I need the previous track"]
  volup = ["turn the volume up", "please make it louder", "can you increase the volume", "could you raise the music volume",
           "I want the volume up"]
  voldown = ["please make it quieter", "can you decrease the volume", "could you lower the music volume", "I want the volume down",
             "turn the volume down"]

  play_score = fuzzMatch(intent, play, "complete")["sorted"][0]["score"]
  scores.append({"action":"play", "score": play_score})
  stop_score = fuzzMatch(intent, stop, "complete")["sorted"][0]["score"]
  scores.append({"action": "stop", "score": stop_score})
  next_score = fuzzMatch(intent, next, "complete")["sorted"][0]["score"]
  scores.append({"action": "next", "score": next_score})
  previous_score = fuzzMatch(intent, previous, "complete")["sorted"][0]["score"]
  scores.append({"action": "previous", "score": previous_score})
  volup_score = fuzzMatch(intent, volup, "complete")["sorted"][0]["score"]
  scores.append({"action": "volup", "score": volup_score})
  voldown_score = fuzzMatch(intent, voldown, "complete")["sorted"][0]["score"]
  scores.append({"action": "voldown", "score": voldown_score})

  action = sorted(scores, reverse=True, key=lambda d: d['score'])[0]["action"]
  print(f"----MEDIA DEBUG----\n{scores}")
  if action == "play":
    print("DEBUG ! MEDIA KAI thinks you want to 'play'")
    media_play()
  elif action == "stop":
    print("DEBUG ! MEDIA KAI thinks you want to 'stop'")
    media_stop()
  elif action == "next":
    print("DEBUG ! MEDIA KAI thinks you want to 'next'")
    media_next()
  elif action == "previous":
    print("DEBUG ! MEDIA KAI thinks you want to 'previous'")
    media_previous()
  elif action == "volup":
    for word in intent.split():
      word = word.strip(".,?!%")
      if word.isdigit():
        print("DEBUG ! MEDIA KAI thinks you want to set the volume.")
        number = int(word)
        if number <= 100:
          media_vol(int(number))
          return True
    print("DEBUG ! MEDIA KAI thinks you want to 'volup'")
    media_volup()
  elif action == "voldown":
    for word in intent.split():
      word = word.strip(".,?!%")
      if word.isdigit():
        number = int(word)
        print("DEBUG ! MEDIA KAI thinks you want to set the volume.")
        if number <= 100:
          media_vol(int(number))
          return True
        else:
          print(f"{bcolors.WARNING}I can't set the volume to {number}.{bcolors.ENDC}")
    print("DEBUG ! MEDIA KAI thinks you want to 'voldown'")
    media_voldown()
  return True
def media_play():
  subprocess.Popen(["playerctl","play"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, env=cleanEnv())
def media_stop():
  subprocess.Popen(["playerctl","pause"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, env=cleanEnv())
def media_next():
  subprocess.Popen(["playerctl","next"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                   start_new_session=True, env=cleanEnv())
def media_previous():
  subprocess.Popen(["playerctl", "previous"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                   start_new_session=True, env=cleanEnv())
def media_volup():
  subprocess.Popen(["pactl", "set-sink-volume", "@DEFAULT_SINK@", "+15%"], stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, start_new_session=True, env=cleanEnv())
def media_voldown():
  subprocess.Popen(["pactl", "set-sink-volume", "@DEFAULT_SINK@", "-15%"], stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, start_new_session=True, env=cleanEnv())
def media_vol(value):
  subprocess.Popen(["pactl", "set-sink-volume", "@DEFAULT_SINK@", str(value)+"%"], stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, start_new_session=True, env=cleanEnv())
def media_attributes(): # For future use
  proc = subprocess.Popen(["playerctl","metadata","--format","{{ artist }}\n{{ title }}"],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True, env=cleanEnv())
  out, err = proc.communicate()
  if proc.returncode == 0 and err == "":
    artist, title = out.rstrip('\n').split('\n', 1)

timers = []
def timeSkill(intent):
  timer = ["set a timer", "set a timer for five minutes", "start a timer", "start a ten minute timer",
           "please set a timer for one hour", "can you set a timer", "could you start a timer for thirty seconds", "I want to set a timer",
           "I need a timer", "create a new timer", "put a timer on for two minutes", "give me a fifteen minute timer",
           "count down from ten minutes", "start a countdown", "start a countdown for three minutes",
           "timer for twenty minutes", "wake me up in an hour", "let me know in five minutes", "tell me when ten minutes have passed",
           "alert me in half an hour"
  ]
  remove_timer = ["cancel the timer", "stop the timer", "delete the timer", "please cancel my timer"]
  check_timer = ["how much time is left on the timer","how long until the timer ends", "check my timer"]
  scores = []
  scores.append({"action": "timer", "score": fuzzMatch(intent, timer, "complete")["sorted"][0]["score"]})
  scores.append({"action": "remove_timer", "score": fuzzMatch(intent, remove_timer, "complete")["sorted"][0]["score"]})
  scores.append({"action": "check_timer", "score": fuzzMatch(intent, check_timer, "complete")["sorted"][0]["score"]})
  scores = sorted(scores, reverse=True ,key=lambda d: d['score'])
  if scores[0]["action"] == "timer":
    timemode = "timer"
  elif scores[0]["action"] == "remove_timer":
    timemode = "remove_timer"
  elif scores[0]["action"] == "check_timer":
    timemode = "check_timer"
  unitCall = False
  number = 0
  setTime = 0
  intent = intent.lower()
  if timemode == "timer":
    while True:
      for i, word in enumerate(intent.split()):
        word = word.strip(",.?!")
        if unitCall:
          if word == "hour" or word == "hours":
            setTime = setTime + number * 3600
          elif word == "minute" or word == "minutes":
            setTime = setTime + number * 60
          elif word == "second" or word == "seconds":
            setTime = setTime + number
          unitCall = False
        if word.isdigit():
          number = int(word)
          unitCall = True
        if unitCall or intent.split()[i-1] in ["an", "a"]:
          for x in ["hour", "hours", "minutes", "minute", "seconds", "second"]:
            if word == x:
              if intent.split()[i - 2].strip(",.?!") == "half":
                number = 0.5
              elif intent.split()[i-1].strip(",.?!") == "an":
                number = 1
              if x == "hour" or x == "hours":
                setTime = setTime + number * 3600
              elif x == "minute" or x == "minutes":
                setTime = setTime + number * 60
              elif x == "second" or x == "seconds":
                setTime = setTime + number
      if setTime == 0:
        intent = Kinput("For how much time?").lower()
        cancelWords = ["cancel", "cancel it", "cancel that", "nevermind", "never mind",
                       "stop", "abort", "quit", "exit", "forget it",
                       "forget about it", "no thanks", "nothing", "leave it", "drop it",
                       "dismiss", "skip", "go back", "don't do it", "not now"]
        if fuzzMatch(intent, cancelWords)["sorted"][0]["score"] > 80:
          print(f"{bcolors.WARNING}Cancelling operation.{bcolors.ENDC}")
          kplay("Cancelling operation.")
          return True
      else:
        break
    return startTimer(setTime)
  elif timemode == "remove_timer":
    message = ""
    if len(timers) == 1:
      print(f"{bcolors.WARNING}Your {buildDuration(int(timers[0]["duration"]))} timer has been cancelled.{bcolors.ENDC}")
      kplay(f"Your {buildDuration(int(timers[0]["duration"]))} timer has been cancelled")
      globals()[timers[0]["ID"]].cancel()
      timers.pop(0)
      return True
    else:
      while True:
        for i, word in enumerate(intent.split()):
          word = word.strip(",.?!")
          if unitCall:
            if word == "hour" or word == "hours":
              setTime = setTime + number * 3600
              unitCall = False
            elif word == "minute" or word == "minutes":
              setTime = setTime + number * 60
              unitCall = False
            elif word == "second" or word == "seconds":
              setTime = setTime + number
              unitCall = False
          if unitCall or intent.split()[i-1] in ["an", "a"]:
            for x in ["hour", "hours", "minutes", "minute", "seconds", "second"]:
              if word == x:
                if intent.split()[i - 2].strip(",.?!") == "half":
                  number = 0.5
                elif intent.split()[i-1].strip(",.?!") == "an":
                  number = 1
                if x == "hour" or x == "hours":
                  setTime = setTime + number * 3600
                elif x == "minute" or x == "minutes":
                  setTime = setTime + number * 60
                elif x == "second" or x == "seconds":
                  setTime = setTime + number
            unitCall = False
          if word.isdigit():
            number = int(word)
            unitCall = True
        if setTime != 0:
          for i, t in enumerate(timers):
            if t["duration"] == setTime:
              globals()[t["ID"]].cancel()
              timers.pop(i)
              return True
          print("I couldn't find a timer with that duration.")
          intent = Kinput("Which timer do you want to cancel?")
          cancelWords = ["cancel", "cancel it", "cancel that", "nevermind", "never mind",
                         "stop", "abort", "quit", "exit", "forget it",
                         "forget about it", "no thanks", "nothing", "leave it", "drop it",
                         "dismiss", "skip", "go back", "don't do it", "not now"]
          if fuzzMatch(intent, cancelWords)["sorted"][0]["score"] > 80:
            print(f"{bcolors.WARNING}Cancelling operation.{bcolors.ENDC}")
            kplay("Cancelling operation.")
            return True
          setTime = 0
          number = 0
          unitCall = False
        else:
          message = ""
          if len(timers) > 1:
            for t in timers:
              message += f"\nA {buildDuration(int(t["duration"]))} timer, with {buildDuration(max(0, int(t["deadline"]-time.monotonic())))} remaining."
            print(f"{bcolors.WARNING}What timer do you want to cancel? You have {len(timers)} timers: {message}{bcolors.ENDC}")
            kplay(f"What timer do you want to cancel? You have {len(timers)} timers: {message}")
          print(f"{bcolors.TIP}💡 Say for example: 'The 10 minute one'.")
          intent = Kinput("")
          setTime = 0
          number = 0
          unitCall = False
          cancelWords = ["cancel", "cancel it", "cancel that", "nevermind", "never mind",
                         "stop", "abort", "quit", "exit", "forget it",
                         "forget about it", "no thanks", "nothing", "leave it", "drop it",
                         "dismiss", "skip", "go back", "don't do it", "not now"]
          if fuzzMatch(intent, cancelWords)["sorted"][0]["score"] > 80:
            print(f"{bcolors.WARNING}Cancelling operation.{bcolors.ENDC}")
            kplay("Cancelling operation.")
            return True
  elif timemode == "check_timer":
    message = ""
    if len(timers) > 1:
      for t in timers:
        message += f"\nA {buildDuration(int(t["duration"]))} timer, with {buildDuration(max(0, int(t["deadline"]-time.monotonic())))} remaining. "
      print(f"{bcolors.WARNING}You have {len(timers)} timers: {message}{bcolors.ENDC}")
      kplay(f"You have {len(timers)} timers: {message}")
    else:
      message += f"a {buildDuration(int(timers[0]["duration"]))} timer, with {buildDuration(max(0, int(timers[0]["deadline"]-time.monotonic())))} remaining. "
      print(f"{bcolors.WARNING}You have {message}{bcolors.ENDC}")
      kplay(f"You have {message}")
    return True

def startTimer(seconds):
  message = buildDuration(seconds)
  kplay(f"Setting a {message} timer.", "success", True)
  print(f"{bcolors.WARNING}Setting a {message} timer.{bcolors.ENDC}")
  start = time.monotonic()
  IDs = []
  for timer in timers:
    IDs.append(timer["ID"])
  ID = max(IDs, default=0)+1
  timers.append({"ID": ID, "duration": seconds, "deadline": start+seconds})
  globals()[ID] = threading.Timer(seconds, timerFinished, args=[seconds, ID])
  globals()[ID].daemon = True
  globals()[ID].start()
  return True
def timerFinished(seconds, ID):
  message = buildDuration(seconds)
  for i, id in enumerate(timers):
    if ID == id["ID"]:
      timers.pop(i)
      break
  kplay(f"Hello! Your timer of {message}has ended", audio="startup", wait=True)
  print(f"Hello! Your timer of {message} has ended.")
def buildDuration(seconds):
  message = ""
  raw_duration = str(datetime.timedelta(seconds=seconds))
  hours = int(raw_duration.split(":")[0])
  minutes = int(raw_duration.split(":")[1])
  seconds = int(raw_duration.split(":")[2])
  message = message + f"{hours} hour" if hours > 0 else message + ""
  if minutes > 0 and seconds > 0 and hours > 0:
    message = message + ", "
  elif minutes > 0 and hours > 0:
    message = message + " and "
  else:
    message = message + " "
  message = message + f"{minutes} minute " if minutes > 0 else message + ""
  message = message + "and " if seconds > 0 and (minutes > 0 or hours > 0) else message + ""
  message = message + f"{seconds} seconds " if seconds > 0 else message + ""
  return message.strip()
