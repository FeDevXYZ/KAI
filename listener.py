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
  owwModel.reset()
  print("WAKE")
  return "WAKE"
# Whisper and mic
from faster_whisper import WhisperModel
import webrtcvad
import queue
wspModel = None
vad = webrtcvad.Vad()
q = queue.Queue()
block = []
def whisperInit():
  global wspModel
  wspModel = WhisperModel("small", device="cpu", compute_type="int8")
def whisperListen():
  q.get_nowait() # clear buffer
  fs, sample_rate = 16000, 16000
  sd.default.samplerate = fs
  sd.default.channels = 1
  while True:
    recording = sd.rec(480, samplerate=sample_rate, dtype="int16")
    sd.wait()
    if vad.is_speech(recording.tobytes(), sample_rate):
      speech = sd.InputStream(blocksize=1280, dtype="int16", callback=recCallback)
      speech.start()
      while vad.is_speech(recording, sample_rate):
        recording = sd.rec(480, samplerate=sample_rate, dtype="int16")
        sd.wait()
        block.append(q.get())
      speech.stop()
      speech.close()
      segments, info = wspModel.transcribe(block, language="it", beam_size=5, vad_filter=True)
      for s in segments:
        print(f"[{s.start:.1f}s -> {s.end:.1f}s] {s.text}")
      break
def recCallback(indata, frames, time, status):
  if status:
    print(status)
  q.put(indata.copy())
if __name__ == "__main__":
  owwInit()
  whisperInit()
  while True:
    while owwListen() != "WAKE":
      pass
    whisperListen()
