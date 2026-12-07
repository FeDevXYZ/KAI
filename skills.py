# Functions and vars
from main import bcolors, user
import subprocess
# Data
import csv
import shutil
from glob import glob
from xdg.DesktopEntry import DesktopEntry
# Machine Learning and comparisons
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from thefuzz import fuzz

sentences = []
intents = []
model = ""

# Get data and fit model
def modelInit():
  global model
  model = Pipeline([
    ("tfidf", TfidfVectorizer()),
    ("classifier", LogisticRegression())
  ])
  # Save sentences and intents to respective lists
  with open("data.csv", "r") as file:
    reader = csv.DictReader(file)
    for row in reader:
      sentences.append(row["sentence"])
      intents.append(row["intent"])

  model.fit(sentences, intents) # Train the model
# Mother function where all the skills will be initialized
def skillsInit():
  init_appSkill()
# Calculates match score of passed arguments
def fuzzMatch(parameter, matches):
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


# ACTION CHOOSER - SKILL ROUTER
def actionChooser(prompt):
  ml_prediction = model.predict([prompt]) # Asks ML model what he thinks
  ml_confidence = round(model.predict_proba([prompt]).max(), 2) # Asks ML model the confidence of prediction
  print(f"DEBUG ! The ML model prediction is {ml_prediction}, with a confidence of {ml_confidence}%.")
  print(f"DEBUG ! {bcolors.WARNING}You wrote '{prompt}'{bcolors.ENDC}")
  if ml_prediction == ["open_app"] or ml_prediction == ["close_app"]: # Route to skill
    outcome = appSkill(prompt, ml_prediction)
    if outcome == True:
      return True
    elif outcome == "missing APP":
      print(f"DEBUG ! {bcolors.WARNING}The code has found no APP slot.{bcolors.WARNING}")
      return False
    else:
      print(f"DEBUG ! {bcolors.WARNING}Unknown error.{bcolors.WARNING}")
      return False
      # Add code for slot solicitation
  # will add elif for every other skill


# SKILLS Behaviors
apps = []
# Finds app - alias - executable data and saves to app.csv
def indexApps():
  with open("app.csv", "w", newline="") as file:
    w = csv.writer(file)
    w.writerow(["app", "alias", "executable"])
    for path in glob("/usr/share/applications/*.desktop"):
      e = DesktopEntry(path)
      if e.getType() == "Application" and not e.getNoDisplay() and not e.getHidden():
        w.writerow([e.getName(), e.getGenericName(), e.getExec()])
# App parser init - Saves app/aliases names contained in app.csv in memory
def init_appSkill():
  with open("app.csv", "r") as file:
    reader = csv.DictReader(file)
    for row in reader:
      apps.append({"app": row['app'], "alias": row["alias"], "executable": row["executable"]})
# Opens and closes apps      Needs indexApps() and init_appSkill() called before
def appSkill(intent, prediction):
  executable = None
  # # Split prompt in chunks
  # words = intent.lower().split()
  # chunks = []
  # for n in (1,2,3):
  #   for i in range(len(words)-n+1):
  #     chunks.append(" ".join(words[i:i+n]))

  # Gets a leaderboard of apps the user could have intended in the intent
  # for a in apps:
  #   names = [a["app"].lower()]
  #   for x in a["alias"].lower().split(","):
  #     if x.strip():
  #       names.append(x.strip())
  #   for name in names:
  #     for chunk in chunks:
  #       score = fuzz.ratio(name, chunk) # "How much is this app similar to what user inserted?"
  #       # The app could be a good correspondence. Checks for ambiguous and saves.
  #       if score > scores[0]["score"]:
  #         found = False
  #         c = len(scores)
  #         xc = 1
  #         for x in scores:
  #           if a["executable"] == x["exec"]:
  #             found = True
  #             if score > x["score"]: x["score"] = score
  #             print(f"DEBUG ! {bcolors.TIP}Code found ambiguous app. {a["app"]} and {x["name"]}. Conflicts resolved. {bcolors.ENDC}")
  #           if found == False and xc == c:
  #             scores.insert(0, {"name": a["app"], "score": score, "exec": a["executable"]})
  #           xc = xc+1
  #       # The app could be a good correspondence. Checks for ambiguous and saves.
  #       elif score > scores[1]["score"]:
  #         found = False
  #         c = len(scores)
  #         xc = 1
  #         for x in scores:
  #           if a["executable"] == x["exec"]:
  #             found = True
  #             if score > x["score"]: x["score"] = score
  #             print(
  #               f"DEBUG ! {bcolors.TIP}Code found ambiguous app. {a["app"]} and {x["name"]}. Conflicts resolved.{bcolors.ENDC}")
  #           if found == False and xc == c:
  #             scores.insert(1, {"name": a["app"], "score": score, "exec": a["executable"]})
  #           xc = xc + 1
  #       # The app could be a good correspondence. Checks for ambiguous and saves.
  #       elif score > scores[2]["score"]:
  #         found = False
  #         c = len(scores)
  #         xc = 1
  #         for x in scores:
  #           if a["executable"] == x["exec"]:
  #             found = True
  #             if score > x["score"]: x["score"] = score
  #             print(
  #               f"DEBUG ! {bcolors.TIP}Code found ambiguous app. {a["app"]} and {x["name"]}. Conflicts resolved. {bcolors.ENDC}")
  #           if found == False and xc == c:
  #             scores.insert(2, {"name": a["app"], "score": score, "exec": a["executable"]})
  #           xc = xc + 1
  #       if len(scores) > 3: # Limits the list to 3 elements
  #         scores.pop()
  s_matches = []
  for a in apps:
    names = [a["app"]]
    for x in a["alias"].split(","):
      if x.strip():
        names.append(x.strip())
    result = fuzzMatch(intent, names)["sorted"]
    best = result[0]["score"] if result else 0
    s_matches.append({"app": a["app"], "exec": a["executable"], "score": best})
  unique = {}
  for m in s_matches:
    if m["exec"] not in unique or m["score"] > unique[m["exec"]]["score"]:
      unique[m["exec"]] = m
  scores = sorted(unique.values(), key=lambda d: d["score"], reverse=True)[:3]
  if not scores or scores[0]["score"] < 80:
    return "missing APP"
  executable = scores[0]["exec"].split()[0]
  if len(scores) > 1 and scores[0]["score"] - scores[1]["score"] < 10:
    while True:
      answer = input(f"{bcolors.WARNING}What app do you want to open?\n1. {scores[0]["app"]}\n2. {scores[1]["app"]}{bcolors.ENDC}\n")
      if answer == "1":
        executable = scores[0]["exec"].split()[0]
        break
      elif answer == "2":
        executable = scores[1]["exec"].split()[0]
        break
  # Choose sub-function
  if prediction == ["open_app"]:
    if openApplication(executable):
      return True
    return False
  elif prediction == ["close_app"]:
    if closeApplication(executable):
      return True
    return False
  raise ValueError(f"appSkill was called, but prediction isn't the in the handled list. \n\n Prediction: {prediction} \n with prompt: {intent}. Report as an issue on Github.")

# Subfunction of appSkill - Opens passed app
def openApplication(app):
  if shutil.which(app) is None:
    print(f"{bcolors.TIP}'{app}' not found. This is an error in the code: report it as an issue on Github.{bcolors.ENDC}")
    return False
  subprocess.Popen(["sudo", "-u", user, app], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
  print(f"{bcolors.TIP}{app} opened.{bcolors.ENDC}")
  return True
# Subfunction of appSkill - Closes passed app
def closeApplication(app):
  if shutil.which(app) is None:
    print(
      f"{bcolors.TIP}'{app}' not found. This is an error in the code: report it as an issue on Github.{bcolors.ENDC}")
    return False
  subprocess.run(["pkill", "-TERM", "-f", app], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
  print(f"{bcolors.TIP}{app} closed.{bcolors.ENDC}")
  return True