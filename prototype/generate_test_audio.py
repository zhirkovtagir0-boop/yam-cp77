#!/usr/bin/env python3
"""Generate harmless WAV files for testing finite and continuous RadioExt playback."""

import math
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SAMPLE_RATE = 44_100
DURATION_SECONDS = 5
AMPLITUDE = 5_000


def write_tone(path: Path, frequency: int, duration: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        frames = bytearray()
        total = SAMPLE_RATE * duration
        for i in range(total):
            fade = min(1.0, i / 2_000, (total - i) / 2_000)
            sample = int(
                AMPLITUDE
                * max(0.0, fade)
                * math.sin(2 * math.pi * frequency * i / SAMPLE_RATE)
            )
            frames.extend(sample.to_bytes(2, byteorder="little", signed=True))
        wav.writeframes(frames)
    print(f"Created {path}")


def main() -> None:
    write_tone(ROOT / "assets" / "test.wav", 440, 12)
    tracks = ROOT / "assets" / "tracks"
    write_tone(tracks / "01-tone-440.wav", 440, DURATION_SECONDS)
    write_tone(tracks / "02-tone-660.wav", 660, DURATION_SECONDS)


if __name__ == "__main__":
    main()
