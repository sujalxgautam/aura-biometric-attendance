import os
import threading
from gtts import gTTS
import sounddevice as sd
import soundfile as sf


class VoiceOutput:

    def __init__(self):
        print("[INFO] Sounddevice Voice Engine Armed.")

    def speak(self, text: str):
        """Generates premium speech and streams it safely via sounddevice arrays."""
        temp_file = "temp_aura_speech.wav"
        try:
            # 1. Generate speech using gTTS (saving as a standard .wav for easy array reading)
            tts = gTTS(text=text, lang="en", tld="com")
            tts.save(temp_file)

            # 2. Read the audio file into memory arrays using soundfile
            data, fs = sf.read(temp_file)

            # 3. Stream the raw array straight to the Linux audio engine
            sd.play(data, fs)
            sd.wait()  # Safely wait for the audio to finish playing

        except Exception as e:
            print(f"[AUDIO ERROR] Sounddevice failed: {e}")

        finally:
            # 4. Clean up the disk footprint immediately
            if os.path.exists(temp_file):
                try:
                    os.remove(temp_file)
                except Exception:
                    pass