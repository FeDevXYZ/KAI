
## Table of contents
#### [👋 Introduction](#hey-kai)
#### [📒 Features](#features)
#### [🕛 What works now](#what-works-now)
#### [⚙️ Included skills behaviors](#included-skills-behaviors)
- [Application skill](#application-skill)
#### [⬇️ Installing and running](#installing-and-running)
#### [💻 Compatibility](#compatibility)
#### [🧱 Architecture](#architecture)
- [How to make new skills](#how-to-make-new-skills)
#### [ℹ️ Other info](#other-info)
- [Network requirements](#network-requirements)
- [Privacy information](#privacy-information)

You are currently in the *KAI: base version* on branch ```main```. If you want to follow developing process and get the latest version of KAI, take a look at *KAI: enhanced*, on branch ```enhanced```
*Every info below is updated to version v1.0*.
# 
![Logo](docs/logo.png)

# Hey KAI!
A voice-controlled desktop assistant designed to understand natural English commands and interact with your computer. Works on slow laptops too!
Data types             |  Main language
:-------------------------:|:-------------------------:
![JSON](https://img.shields.io/badge/json-5E5C5C?style=for-the-badge&logo=json&logoColor=white)  |  ![Python](https://img.shields.io/badge/Python-FFD43B?style=for-the-badge&logo=python&logoColor=blue)


## Screenshots

![Terminal](docs/terminal.png)

## Why I made it

Everyone has at least once been bored to take their own computer and check on a task, or open an app. It happens. **KAI is made to fix that**. Call him and everything can be done *with the right skills*.

Most of the voice assistants on the market are based on old or discontinued skills, and they don't get to do much on their own. My target is to make KAI a great assistant, and the best thing is that KAI is designed to work **primarily offline**, with optional online services for extended functionality. 
## Features
****KAI**** uses python, with many libraries like ***sklearn and TheFuzz*** for text parsing capabilities, and ***RealtimeSTT combined with OpenWakeWord*** to record, process and transcribe text.

You can always use KAI, even when offline. You only need a Wi-Fi connection at setup and if you install skills that require Wi-Fi. 

*Scroll for more information about network requirements.*
### Main strengths, in a few words 
- **Wake Word detection**: activate KAI hands-free saying "Hey Jarvis"
- **Speech recognition**: convert speech to text with RealtimeSTT, a library based on OpenAI whisper models.
- **Natural language understanding**: TF-IDF and logistic regression classify your words based on real cases.
- **Application Indexing**: KAI makes a list of your applications to enhance understanding of requests. 
*Scroll for privacy information.*
- **Dual interaction mode**: choose between microphone-based communication or manual input.
- **Simple integration**: create skills for KAI by adding sentences to data.csv and add behavior in the code.

## Installing and running

1. Go to the releases page
2. Download `kai-linux-cachyos.tar.gz`
3. On Linux, extract the archive and run `./kai-linux` from the extracted `kai-linux` directory

### Compile from the source
Make sure you have all the dependencies listed in [pyproject.toml](https://github.com/FeDevXYZ/KAI/blob/main/pyproject.toml).

```
git clone https://github.com/FeDevXYZ/KAI.git
cd KAI
python main.py
```
## Compatibility
KAI is built on **CachyOS**, an OS based on Arch. It will work on other linux distros where:
- **PyXDG** library works, and fetches .desktop files correctly
- **Pipewire** is supported (recommended) or other audio input system is supported.
- **User-level application launching** is supported.
## What works now?
As KAI is still in a development state, only these functions are available.
- Wake word detection (OpenWakeWord)
- Voice recognition (RealtimeSTT)
- Intent classification (TF-IDF + Logistic Regression)

#### Included skills
- Application skill

## Architecture

KAI has a somewhat complicated architecture. In a few words, this is how KAI really makes your voice an action:
1. The **setup** phase at startup starts all the libraries, and trains TF-IDF + Logistic Regression, the core of KAI, that we will refer to using 'ML' name.
2. KAI sets the mode using **saveMode()** which passes info between *main.py* (the wrapper) and *skills.py* (the main logic). It both sets mode to 'manual' or 'microphone' and sends user messages.
3. If mode is set to 'microphone', subprocess opens *listener.py* and waits for outputs, sent by print() calls.
4. The user sends a *prompt*, using the keyboard or the microphone.
5. The ML model compares the prompt to its knowledge in *data.csv*, and determines what intent the user had. **skillRouter()** is called.
6. ```skillRouter()``` determines if the prediction is trustworthy enough based on **ML confidence** value, and if it is *more than 80* it calls respective skills. 

### How to make new skills
This step is still a work in progress. If you want to make new skills now, you'd have to edit KAI's code directly.
 
#### For your knowledge, here are some tips that can help you.
##### **Kinput()**
To ask for user input, use **Kinput** function: it works as a normal input() in 'manual' mode, and requests audio to listener.py through port 9001 if mode is set to 'microphone'.  
| It returns the inputted text.  
| Example usage: ``` print(Kinput('What do you want to do?')) ```. 
##### **kplay()**
To print a text, combine **kplay()** function to ```print()```. It accepts ```sentence``` str, ```audio``` str, and ```wait``` bool.  

| sentence | audio    | bool    |
| :---:   | :---: | :---: |
| The words KAI will speak. Usually same as ```print()``` message | An audio to play before speech   | If ```True``` waits for audio end before speech play.  |

**Supported ```audio``` values** 
| Value | Description | Path |
| :---:   | :---: | :---: |
| ```startup``` | Tech startup | ```sounds/startup.mp3``` |
| ```recording``` | Small rec tone | ```sounds/recording.mp3``` |
| ```error``` | Negative tone | ```sounds/error.mp3``` |
| ```success``` | Positive tone | ```sounds/success.mp3``` |

##### **fuzzMatch()**
A faster way to use TheFuzz library. It needs a ```string```, for the text to match, and a ```list``` for the names to compare with. It splits the string in chunks and compares them with the list elements, saving a value for each element in the list with score of match.  
##### | It returns two lists of dicts: 
- ```matches```, with every match and score, following the original list order.
- ```sorted```, with every match and score, where higher scores are put on top.  

| Example usage: ```print(fuzzMatch('Open firefox', apps)['sorted'][0])``` that prints the best match's dict.
## Included skills behaviors
Every skill listed below is already included in KAI, so all the requirements are already satisfied by the program.
### Application skill
**Overview**: Open and close apps installed in your system. This skill is included in KAI, so all the libraries are already installed.

#### Architecture:
- Firstly, **indexApps()** needs to be called. This function creates or opens *app.csv* file and makes one row for each app. Each row contains the *name*, some *aliases*, and the *executable*. It uses **PyXDG** library to parse .desktop files in */usr/share/applications*. 
- Then, **init_appSkill()** needs to be called. This function reads *app.csv* file and loads the data in the script memory in the form of a *list of dicts*, called "apps".
- The main function, **appSkill()** is called if ML intents are "open_app" or "close_app". The first thing it does is call fuzzMatch, passing user prompt and *apps* aliases and names. If the top score is more than 80, it means an app has been found and passes to the next step. It builds a list with the top 3 matches and if the first and second one are less than 10 points apart it asks what app to open. It then saves executable and appName variables and chooses a sub-function, based on ML prediction.

CASE 1 - *ML prediction is "open_app"*
- appSkill calls **openApplication()** passing the executable removing any system arguments.
- The function checks if *shutil* library recognizes that executable, and if it does it opens a process and returns True.

CASE 2 - *ML prediction is "close_app"*
- appSkill calls **closeApplication()** passing the executable removing any system arguments.
- The function checks if *shutil* library recognizes that executable, and if it does it calls pkill and returns True.

#### Requirements:
This skill requires the listed libraries:
- **PyXDG** to parse .desktop files.
- **shutil** to verify executables.
- **subprocess** to execute actions.
## Other info
### Network requirements
**Wi-Fi is not needed for bare functioning of KAI.** 

However, some functions might not be available. Some **skills** could require internet to make requests to external servers, and without it, they could **fail to boot up**. 

KAI needs a network connection to **download OpenWakeWord models and tiny.en Whisper model**. Without an internet connection this step will not complete resulting in a **setup failure**.


KAI also uses *Microsoft edge-tts* to generate a voice. This is because other libraries offered a bad voice quality, and often required powerful computers. KAI will still boot without it, but **assistant voice will not be available**.

### Privacy information
KAI doesn't, at its current state, send user data to external servers except for Microsoft edge-tts. Every collected data (App indexing, user info) is purely used for KAI functioning. 

In detail:
| Data        | Collected for | Saved in |
| ----------- | ------------- | ------------- |
| User name (user-input) | Customize greetings and answers. | ~/.config/kai/config.json |
| Microphone audio   | Recognize wake-word and transcribe commands. | Model cache (RealtimeSTT and OpenWakeWord) |
| Installed apps | Identify programs to open/close. | app.csv |
| Interaction mode (user-input) | Know whether to record audio or wait for inputs. | Script local memory |

The one and only exception is ***Microsoft edge-tts*** service. KAI speeches are converted to audio using this online model. For this reason users are invited to **not include sensitive data in KAI conversations**.

The microphone libraries, **RealtimeSTT** and **OpenWakeWord**, both work using local hardware, and data does not leave your system. 

! *Third-party skills* (not installed in base KAI) could have their own privacy information.
