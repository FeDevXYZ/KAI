import sys
import multiprocessing
if __name__ == '__main__':
  # Frozen build: RealtimeSTT starts worker processes with multiprocessing. Without this call each worker re-runs
  # this whole script (second Flask on port 9001, more listeners...) instead of doing its job. Must stay first.
  multiprocessing.freeze_support()
import threading
import warnings
from flask import Flask
import logging
import flask.cli

logging.getLogger("werkzeug").setLevel(logging.ERROR)
flask.cli.show_server_banner = lambda *args: None
warnings.filterwarnings(
  action="ignore",
  message="Specified provider 'CUDAExecutionProvider'",
  category=UserWarning
)
app = Flask(__name__)

audioRequested = False
@app.route('/requestAudio/', methods=['GET'])
def requestAudio():
    global audioRequested
    if not audioRequested:
      audioRequested = True
      return "Accepted", 202
    else:
      return "Rejected", 202

SAMPLE_RATE = 16000
FRAME_SIZE = 1280
WAKE_KEY = "hey_jarvis_v0.1"
THRESHOLD = 0.5
owwModel = ""
micAnnounced = False
# Open wake word and microphone
import sounddevice as sd             # Microphone
import openwakeword                  # Main lib
from openwakeword.model import Model # ML model
def owwInit():
  global owwModel
  paths = [p for p in openwakeword.get_pretrained_model_paths() if "hey_jarvis" in p]
  owwModel = Model(wakeword_model_paths=paths)
def owwListen():
  global audioRequested, micAnnounced
  with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="int16", blocksize=FRAME_SIZE, device="pipewire") as stream:
    while not audioRequested:
      data, overflowed = stream.read(FRAME_SIZE)
      if not micAnnounced:
        print("Microphone ready, say the wake word.", file=sys.stderr, flush=True)
        micAnnounced = True
      frame = data[:, 0]
      scores = owwModel.predict(frame)
      if scores[WAKE_KEY] > THRESHOLD:
        break
  owwModel.reset()
  if audioRequested:
    return
  print("WAKE")
  return "WAKE"
from RealtimeSTT import AudioToTextRecorder
recorder = ""
def sttInit():
  global recorder
  recorder = AudioToTextRecorder(
    model="tiny.en",
    language="en",
    post_speech_silence_duration=0.8,
    compute_type="int8",
    device="cpu",
    silero_deactivity_detection=True,
    spinner=False
  )
def audioRequest():
  global audioRequested
  recorder.clear_audio_queue()
  recorder.wait_audio()
  recorder.continuous_listening = False
  recorder.start_recording_on_voice_activity = False
  text = recorder.transcribe()
  if text.strip():
    print(text)
  else:
    print('EMPTY')
  audioRequested = False
def appRun():
  app.run("127.0.0.1", 9001)
def main():
  while True:
    if not audioRequested:
      owwListen()
    else:
      audioRequest()
if __name__ == '__main__':
    threading.Thread(target=appRun, daemon=True).start()
    owwInit()
    sttInit()
    main()
