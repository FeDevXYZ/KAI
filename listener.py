import warnings
warnings.filterwarnings(
  action="ignore",
  message="Specified provider 'CUDAExecutionProvider'",
  category=UserWarning
)

import openwakeword                  # Wake words
from RealtimeSTT import AudioToTextRecorder # Main lib
jarvis = [p for p in openwakeword.get_pretrained_model_paths("onnx") if "hey_jarvis" in p][0]
recorder = ""
def sttInit():
  global recorder
  recorder = AudioToTextRecorder(
    wakeword_backend="oww",
    openwakeword_model_paths=jarvis,
    wake_words_sensitivity=0.35,
    wake_word_buffer_duration=1.0,
    model="small",
    language="en",
    silero_deactivity_detection=True,
    post_speech_silence_duration=0.8,
    on_vad_start=vad_start,
    on_vad_stop=vad_stop,
    on_wakeword_detected=wakeword,
    on_wakeword_timeout=wakewordTM,
    wake_word_timeout=5.0
  )
def process_text(text):
  print("Transcribed:", text)
def vad_start():
  print("[VAD] Voice detected")
def vad_stop():
  print("[VAD] Voice ended")
def wakeword():
  print("WAKE")
def wakewordTM():
  print("WAKE_TM")
if __name__ == '__main__':
    sttInit()
    while True:
      print(recorder.text())