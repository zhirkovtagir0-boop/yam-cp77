#!/usr/bin/env python3
"""Generate a short, harmless WAV test tone using only the Python standard library."""

import math
import wave
from pathlib import Path

OUT = Path(__file__).resolve().parent / "assets" / "test.wav"
SAMPLE_RATE = 44_100
DURATION_SECONDS = 12
FREQUENCY_HZ = 440
AMPLITUDE = 5_000


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        frames = bytearray()
        for i in range(SAMPLE_RATE * DURATION_SECONDS):
            # Gentle fade-in and fade-out to avoid abrupt clicks.
            fade = min(1.0, i / 2_000, (SAMPLE_RATE * DURATION_SECONDS - i) / 2_000)
            sample = int(AMPLITUDE * max(0.0, fade) * math.sin(2 * math.pi * FREQUENCY_HZ * i / SAMPLE_RATE))
            frames.extend(sample.to_bytes(2, byteorder="little", signed=True))
        wav.writeframes(frames)
    print(f"Created {OUT}")


if __name__ == "__main__":
    main()
