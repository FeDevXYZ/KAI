from main import bcolors, user
import subprocess

# ACTION CHOOSER - SKILL ROUTER
def actionChooser(prompt):
  print(f"\n{bcolors.WARNING}You wrote '{prompt}'{bcolors.ENDC}")
  if appSkill(prompt):
    return
  # will add elif for every other skill

# SKILLS Behaviors
def appSkill(intent):
  kw_application_open = [
    "Open", "Launch", "Start", "Run", "Execute", "Boot", "Fire", "Load", "Bring up"
  ]

  for p in kw_application_open:
    if p.lower() in intent.lower().strip():
      app = intent.replace(p.lower(), '').strip()
      print(f"Skill {bcolors.WARNING}Application{bcolors.ENDC} has been called.")
      print(f"App: {bcolors.WARNING}{app}{bcolors.ENDC}")
      if openApplication(app):
        return True
      else:
        return False
  return False


def openApplication(app):
  try:
    subprocess.Popen(["sudo", "-u", user, app], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"{bcolors.TIP}{app} opened.{bcolors.ENDC}")
    return True
  except FileNotFoundError:
    print(f"{bcolors.WARNING}App not found.{bcolors.ENDC}")
    return False