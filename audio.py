from flask import Flask, request, jsonify
import pygame # Play audio
import edge_tts # TTS - Microsoft
import threading
import os
import asyncio

user = os.getenv("SUDO_USER")
AUDIO_FILE = f"/home/federico/kai_audio.mp3"
app = Flask(__name__)

def pygameInit():
  pygame.mixer.pre_init(44100, -16, 2, 1024)
  pygame.init()
  pygame.mixer.init()
def kplay(sentence):
  threading.Thread(
    target=lambda: asyncio.run(_kplay(sentence)),
    daemon=True
  ).start()
async def _kplay(sentence):
  result = edge_tts.Communicate(sentence, "en-CA-LiamNeural")
  await result.save(AUDIO_FILE)
  pygame.mixer.music.load(AUDIO_FILE)
  pygame.mixer.music.play()

@app.route("/speak", methods=["POST"])
def speak():
    sentence = request.json["text"]

    threading.Thread(
        target=kplay,
        args=(sentence,),
        daemon=True
    ).start()

    return jsonify({"status": "received"})

app.run(host="127.0.0.1", port=9001)