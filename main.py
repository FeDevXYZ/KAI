# Hey KAI!
# Voice assistant for PCs

# IMPORTS
import keyboard # Hotkeys
import pyfiglet # Text art
import time     # Wait funs
import skills   # Real behavior
import os       # User id
import sys      # System vars
import termios  # Flush buffer
import datetime # What time is it?

# VARIABLES AND CLASSES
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

prompt = None
name = None
user = os.getenv("SUDO_USER")

def clear(): # Clear terminal for a cleaner look
  os.system('cls' if os.name == 'nt' else 'clear')

def bcolors_test(): # tests colors
  print(bcolors.HEADER+"HEADER")
  print(bcolors.OKBLUE + "OKBLUE")
  print(bcolors.OKCYAN + "OKCYAN")
  print(bcolors.OKGREEN + "OKGREEN")
  print(bcolors.WARNING + "WARNING")
  print(bcolors.TIP + "TIP")
  print(bcolors.FAIL + "FAIL")
  print(bcolors.ENDC)
  print(bcolors.BOLD + "BOLD")
  print(bcolors.UNDERLINE + "UNDERLINE")

def called():
  global name
  global prompt

  clear()
  print(bcolors.BOLD+bcolors.WARNING+pyfiglet.figlet_format("KAI", font="roman")+bcolors.ENDC)

  # Should KAI use Good morning, afternoon, or evening?
  formula = ""
  hour = int(datetime.datetime.now().strftime("%H"))
  if 13 > hour >= 6:
    formula = "morning"
  elif 18 > hour >= 13:
    formula = "afternoon"
  elif 24 > hour >= 18:
    formula = "evening"

  if name is None: # First meet
    print(bcolors.WARNING+f"Good {formula}. This is our first time talking together. May I know your name?")
    print(bcolors.TIP+"💡 Change this later in settings")
    time.sleep(0.5)
    termios.tcflush(sys.stdin, termios.TCIFLUSH)
    name = str(input(bcolors.ENDC+"You can call me: "))
    time.sleep(0.8)
    print(bcolors.WARNING+f"Hello {name}, nice to meet you. What would you like to do today?"+bcolors.ENDC)
    termios.tcflush(sys.stdin, termios.TCIFLUSH)
    prompt = input("").replace("▒@sk", "").strip()  # User sends here the intent
  elif name is not None:
    termios.tcflush(sys.stdin, termios.TCIFLUSH)
    prompt = input(f"{bcolors.WARNING}What would you like to do today?{bcolors.ENDC}\n").replace("▒@sk", "").strip() # User sends here the intent
  skills.actionChooser(prompt)

if __name__ == "__main__":
  print("Indexing apps...")
  skills.indexApps()
  print("App indexing done")
  time.sleep(0.4)
  print("Initiating skills...")
  skills.skillsInit()
  print("Skills initialization done.")
  time.sleep(0.4)
  print("Initiating ML model...")
  skills.modelInit()
  print("Model initialization done.")

  keyboard.add_hotkey('windows+k', called, suppress=True)
  keyboard.add_hotkey('windows+c', bcolors_test, suppress=True)
  keyboard.wait('esc')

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
        score = fuzz.token_set_ratio(name, chunk)
        scores.append({"match": params, "score": score})
  scores_sort = sorted(scores, key=lambda d: d['score'])
  return {
    "matches": scores,
    "sorted": scores_sort
  }