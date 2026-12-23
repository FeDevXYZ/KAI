# Hey KAI!
# Voice assistant for PCs
# IMPORTS
import pyfiglet # Text art
from skills import bcolors, time, Kinput, kplay, indexApps, skillsInit, modelInit, pygameInit, actionChooser, saveMode, messages, cleanEnv
import os       # User id
import sys      # System vars
import termios  # Flush buffer
import datetime # What time is it?
import threading # More operations at the same time
import subprocess # Launch processes (oww)
import json     # Saves (name)
from pathlib import Path

# VARIABLES AND CLASSES
prompt = None
name = None
user = os.getenv("SUDO_USER")

def clear(): # Clear terminal for a cleaner look
  if os.name == 'nt':
    os.system('cls')
  else:
    subprocess.run(["clear"], env=cleanEnv())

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

CONFIG = Path.home() / ".config" / "kai" / "config.json"
def loadName():
  try:
    return json.loads(CONFIG.read_text()).get("name") or None
  except (FileNotFoundError, json.JSONDecodeError):
    return None
def saveName(name):
  CONFIG.parent.mkdir(parents=True, exist_ok=True)
  CONFIG.write_text(json.dumps({"name": name}))

def audioListen():
  test = subprocess.Popen(["whoami"], stdout=subprocess.PIPE, text=True)
  print(f"Welcome, {test.stdout.read().strip()}")
  if getattr(sys, "frozen", False):
    listener = Path(sys.executable).with_name("listener-linux")
    orb = Path(sys.executable).with_name("orb-linux")
    command_listener = [str(listener)]
    command_orb = [str(orb)]
  else:
    listener = Path(__file__).resolve().with_name("listener.py")
    orb = Path(__file__).resolve().with_name("orb.py")
    command_listener = [sys.executable, "-u", str(listener)]
    command_orb = [sys.executable, "-u", str(orb)]
  result = subprocess.Popen(
    command_listener,
    stdout=subprocess.PIPE,
    text=True,
    bufsize=1,
    env=cleanEnv()
  )
  subprocess.Popen(
    command_orb,
    stdout = subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
    env=cleanEnv()
  )

  for line in result.stdout:
    output = line.strip()
    if not output:
      continue
    if output == "WAKE":
      messages.put(("WAKE", None))
    else:
      saveMode(2, "", output)

lock = False
def called():
  global name, prompt, lock
  name = loadName()
  if not lock:
    lock = True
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
      kplay(f"Good {formula}. This is our first time talking together. May I know your name?", audio="startup", wait=True)
      time.sleep(0.5)
      termios.tcflush(sys.stdin, termios.TCIFLUSH)
      name = str(Kinput(bcolors.ENDC+"You can call me: ")).replace('.','').replace(',','')
      saveName(name)
      while True:
        print(bcolors.WARNING + f"Your name is {name}, correct?"+bcolors.ENDC)
        kplay(f"Your name is {name}, correct?")
        answer = str(Kinput(bcolors.ENDC + "Yes/No | ")).replace('.', '').replace(',', '')
        if answer.lower() == "no":
          print(bcolors.WARNING + f"I am sorry. What should I call you?" + bcolors.ENDC)
          kplay(f"I am sorry, what should I call you?")
          name = str(Kinput(bcolors.ENDC+"You can call me: ")).replace('.','').replace(',','')
        elif answer.lower() == "yes":
          break
      termios.tcflush(sys.stdin, termios.TCIFLUSH)
      time.sleep(0.8)
      print(bcolors.WARNING+f"Hello {name}, nice to meet you. What would you like to do today?"+bcolors.ENDC)
      kplay(f"Hello {name}, nice to meet you. What would you like to do today?")
      termios.tcflush(sys.stdin, termios.TCIFLUSH)
      prompt = Kinput("").replace("▒@sk", "").strip()  # User sends here the intent
    elif name is not None:
      termios.tcflush(sys.stdin, termios.TCIFLUSH)
      prompt = Kinput(f"{bcolors.WARNING}Hello {name}, what would you like to do today?{bcolors.ENDC}\n").replace("▒@sk", "").strip() # User sends here the intent
    if actionChooser(prompt): lock = False; time.sleep(5); return True
    lock = False
    return False
  else:
    return False

if __name__ == "__main__":
  # Kill a stale listener from a previous run (it holds port 9001): "listener.py" from source, "listener-linux" when frozen
  subprocess.run(["pkill","-9","-f","listener\\.py|listener-linux"])
  subprocess.run(["pkill", "-9", "-f", "orb\\.py|orb-linux"])
  print("Indexing apps...")
  indexApps()
  print("App indexing done")
  time.sleep(0.4)
  print("Initiating skills...")
  skillsInit()
  print("Skills initialization done.")
  time.sleep(0.4)
  print("Initiating ML model...")
  modelInit()
  print("Model initialization done.")
  time.sleep(0.4)
  print("Initiating audio mixer...")
  pygameInit()
  print("Audio mixer initialization done.")
  for i in range(3):
    print("")
  mode = input("Press 'Enter' to activate microphone mode or enter 'manual' to start loop without the need of it.")
  if mode.lower() == "manual":
    saveMode(1, "manual", "")
    while True:
      called()
  else:
    saveMode(1, "microphone", "")
    print("Initialization of Microphone models...")
    threading.Thread(target=audioListen, daemon=True).start()
    print("Microphone listener started.")
    print("Waiting for microphone to boot...")
    while True:
      event, content = messages.get()
      if event == "WAKE":
        called()