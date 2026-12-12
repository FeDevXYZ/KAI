# Hey KAI!
# Voice assistant for PCs
from sys import dont_write_bytecode

# IMPORTS
import pyfiglet # Text art
from skills import bcolors, time, Kinput, kplay, indexApps, skillsInit, modelInit, pygameInit, actionChooser, saveMode
import os       # User id
import sys      # System vars
import termios  # Flush buffer
import datetime # What time is it?
import threading # More operations at the same time
import subprocess # Launch processes (oww)

# VARIABLES AND CLASSES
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
message = ""
status = None
def audioListen():
  global status
  global message
  status = None
  test = subprocess.Popen(["whoami"], stdout=subprocess.PIPE, text=True)
  print(f"Welcome, {test.stdout.read()}")
  result = subprocess.Popen([sys.executable, "-u", "./listener.py"], stdout=subprocess.PIPE, text=True)
  while True:
    message = ""
    for line in result.stdout:
      output = line.strip()
      if output == "WAKE":
        status = "WAKE"
        return "WAKE"
      else:
        message = output
        saveMode(2, "", message)

lock = False
def called():
  global name, prompt, lock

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
      kplay(f"Good {formula}. This is our first time talking together. May I know your name?")
      print(bcolors.WARNING+f"Good {formula}. This is our first time talking together. May I know your name?")
      print(bcolors.TIP+"💡 Change this later in settings")
      time.sleep(0.5)
      termios.tcflush(sys.stdin, termios.TCIFLUSH)
      name = str(Kinput(bcolors.ENDC+"You can call me: "))
      time.sleep(0.8)
      kplay(f"Hello {name}, nice to meet you. What would you like to do today?")
      print(bcolors.WARNING+f"Hello {name}, nice to meet you. What would you like to do today?"+bcolors.ENDC)
      termios.tcflush(sys.stdin, termios.TCIFLUSH)
      prompt = Kinput("").replace("▒@sk", "").strip()  # User sends here the intent
    elif name is not None:
      termios.tcflush(sys.stdin, termios.TCIFLUSH)
      prompt = Kinput(f"{bcolors.WARNING}What would you like to do today?{bcolors.ENDC}\n").replace("▒@sk", "").strip() # User sends here the intent
    if actionChooser(prompt): lock = False; time.sleep(5); return True
    lock = False
    return False
  else:
    return False

if __name__ == "__main__":
  uid = os.getenv("SUDO_UID")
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
  while True:
    if mode.lower() == "manual":
      saveMode(1, "manual", "")
      while True:
        called()
    else:
      saveMode(1, "microphone", "")
      print("Initialization of Microphone models...")
      threading.Thread(target=audioListen, daemon=True).start()
      print("Microphone models initialized.")
      time.sleep(0.5)
      print(f"{bcolors.TIP}{bcolors.UNDERLINE}The microphone device might need a few seconds to boot up.{bcolors.ENDC}")
      while not status:
        pass
      if status:
        called()