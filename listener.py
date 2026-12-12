import warnings
warnings.filterwarnings(
  action="ignore",
  message="Specified provider 'CUDAExecutionProvider'",
  category=UserWarning
)

SAMPLE_RATE = 16000
FRAME_SIZE = 1280
WAKE_KEY = "hey_jarvis_v0.1"
THRESHOLD = 0.5
owwModel = ""
# Open wake word and microphone
import sounddevice as sd             # Microphone
import openwakeword                  # Main lib
from openwakeword.model import Model # ML model
def owwInit():
  global owwModel
  paths = [p for p in openwakeword.get_pretrained_model_paths() if "hey_jarvis" in p]
  owwModel = Model(wakeword_model_paths=paths)
def owwListen():
  with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="int16", blocksize=FRAME_SIZE, device="pipewire") as stream:
    while True:
      data, overflowed = stream.read(FRAME_SIZE)
      frame = data[:, 0]
      scores = owwModel.predict(frame)
      if scores[WAKE_KEY] > THRESHOLD:
        break
  owwModel.reset ()
  print("WAKE")
  return "WAKE"
from RealtimeSTT import AudioToTextRecorder
recorder = ""
def sttInit():
  global recorder
  recorder = AudioToTextRecorder(
    model="small",
    language="en",
    post_speech_silence_duration=0.8,
    compute_type="int8",
    device="cpu",
    silero_deactivity_detection=True
  )
def vad_start():
    print("[VAD] Voice detected")
def vad_stop():
    print("[VAD] Voice ended")
    recorder.shutdown()
if __name__ == '__main__':
    owwInit()
    sttInit()
    while True:
      if owwListen() == "WAKE":
        text = recorder.text()
        if text:
          print(text)
