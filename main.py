import sounddevice as sd
import numpy as np
import requests
import time

#--- CONFIG ---
class ScannerConfig:
    KTOR_URL = "http://127.0.0.1:8080/events"

    DEVICE_INDEX = 10 # Default, run audio_check.py to confirm index
    CHANNELS = 1
    SAMPLE_RATE = 44100
    BLOCK_SIZE = 2205 #50ms chunks

    DIP_THRESHOLD = 0.48 # TUNE TO USER DEVICE
    VOICE_CEILING = .80 # TUNE TO USER DEVICE

class Sentinel:
    def __init__(self):
        self.is_hopping = False
        self.is_transmitting = False

    def emit (self, event_type, data=None):
        #To KTOR Backend
        payload = { "type": event_type, "timestamp": time.time() }
        if data:
            payload.update(data)

        try:
            requests.post(ScannerConfig.KTOR_URL, json=payload, timeout=0.05)
            print(f"DEBUG: Sent {event_type}")
        except Exception as e:
            print(f"DEBUG: Server Error - {event_type}")

    def callback(self, indata, frames, time_info, status):
        rms = np.sqrt(np.mean(indata**2)) # Get Volume

        print(f"RMS: {rms:.6f} | State: {'HOPPING' if self.is_hopping else 'IDLE'}")

        # Detect Channel Hop
        if rms < ScannerConfig.DIP_THRESHOLD:
            if not self.is_hopping:
                self.is_hopping = True
                self.emit("SCANNER_HOP")

        # Return to Audio at end of Hop
        elif rms >= ScannerConfig.DIP_THRESHOLD:
            if self.is_hopping:
                self.is_hopping = False

        # Transmission Detection (Voice over Static)
        if rms > ScannerConfig.VOICE_CEILING:
            if not self.is_transmitting:
                self.is_transmitting = True
                self.emit("VOICE_START", {"rms": float(rms)})
        elif rms < ScannerConfig.VOICE_CEILING and self.is_transmitting:
            self.is_transmitting = False
            self.emit("VOICE_END")

        # Console Feedback
        print(f"RMS: {rms:.4f} | Hop: {self.is_hopping} | Voice: {self.is_transmitting}")

def find_device_index(name_query):
    devices = sd.query_devices()
    for i, dev in enumerate(devices):
        # We look for 'default' or 'pulse' or 'pipewire'
        if name_query.lower() in dev['name'].lower() and dev['max_input_channels'] > 0:
            return i
    return None

def run_sentinel():
    target_index = find_device_index("default") or find_device_index("pulse") or 10

    sentinel = Sentinel()
    print(f"--- Sentinel Live ---")
    print(f"Auto-selected Device Index: {target_index}")

    try:
        with sd.InputStream(device=target_index,
                            channels=ScannerConfig.CHANNELS,
                            samplerate=ScannerConfig.SAMPLE_RATE,
                            blocksize=ScannerConfig.BLOCK_SIZE,
                            callback=sentinel.callback):
            while True:
                time.sleep(0.1)
    except KeyboardInterrupt:
        print("\n AA Sentinel Shutting Down")
if __name__ == "__main__":
    run_sentinel()