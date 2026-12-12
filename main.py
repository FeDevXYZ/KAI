# Hey KAI!
# Voice assistant for PCs
from sys import dont_write_bytecode

# IMPORTS
import pyfiglet # Text art
import time     # Wait funs
import skills   # Real behavior
import os       # User id
import sys      # System vars
import termios  # Flush buffer
import datetime # What time is it?
import threading # More operations at the same time
import subprocess # Launch processes (oww)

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
message = ""
def audioListen():
  global message
  test = subprocess.Popen(["whoami"], stdout=subprocess.PIPE, text=True)
  print(f"Welcome, {test.stdout.read()}")
  result = subprocess.Popen([sys.executable, "-u", "./listener.py"], stdout=subprocess.PIPE, text=True)
  while True:
    message = ""
    for line in result.stdout:
      output = line.strip()
      if output == "WAKE":
        called()
      else:
        message = output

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
      skills.kplay(f"Good {formula}. This is our first time talking together. May I know your name?")
      print(bcolors.WARNING+f"Good {formula}. This is our first time talking together. May I know your name?")
      print(bcolors.TIP+"💡 Change this later in settings")
      time.sleep(0.5)
      termios.tcflush(sys.stdin, termios.TCIFLUSH)
      name = str(skills.Kinput(bcolors.ENDC+"You can call me: "))
      time.sleep(0.8)
      skills.kplay(f"Hello {name}, nice to meet you. What would you like to do today?")
      print(bcolors.WARNING+f"Hello {name}, nice to meet you. What would you like to do today?"+bcolors.ENDC)
      termios.tcflush(sys.stdin, termios.TCIFLUSH)
      prompt = skills.Kinput("").replace("▒@sk", "").strip()  # User sends here the intent
    elif name is not None:
      termios.tcflush(sys.stdin, termios.TCIFLUSH)
      prompt = skills.Kinput(f"{bcolors.WARNING}What would you like to do today?{bcolors.ENDC}\n").replace("▒@sk", "").strip() # User sends here the intent
    if skills.actionChooser(prompt): lock = False; time.sleep(5); return True
    lock = False
    return False
  else:
    return False

if __name__ == "__main__":
  uid = os.getenv("SUDO_UID")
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
  time.sleep(0.4)
  print("Initiating audio mixer...")
  skills.pygameInit()
  print("Audio mixer initialization done.")
  for i in range(3):
    print("")
  mode = input("Press 'Enter' to activate microphone mode or enter 'manual' to start loop without the need of it.")
  if mode.lower() == "manual":
    while True:
      called()
  else:
    print("Initialization of Microphone models...")
    threading.Thread(target=audioListen, daemon=True).start()
    print("Microphone models initialized.")
    time.sleep(0.5)
    print(f"{bcolors.TIP}{bcolors.UNDERLINE}The microphone device might need a few seconds to boot up.{bcolors.ENDC}")
    while True:
      time.sleep(0.1)