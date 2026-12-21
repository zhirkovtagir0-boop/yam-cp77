# YAM local stream prototype

This is a local compatibility test between an HTTP audio endpoint and RadioExt. It does not connect to Yandex Music yet.

## Requirements

- Windows 10/11
- Python 3.10+ (no third-party packages)
- Cyberpunk 2077 with CET, RED4ext and RadioExt installed

## 1. Generate test audio

Open a terminal in this folder and run:

```powershell
py generate_test_audio.py
```

This creates:

- `assets/test.wav` — the original 12-second finite test tone.
- `assets/tracks/01-tone-440.wav` and `02-tone-660.wav` — two 5-second tracks for the live playlist test.

Generated WAV files are ignored by Git.

## 2. Start the local server

```powershell
py server.py
```

The service binds to `127.0.0.1` only.

- Health check: http://127.0.0.1:18472/health
- Finite compatibility test: http://127.0.0.1:18472/radio.wav
- Experimental continuous playlist: http://127.0.0.1:18472/radio-live.wav

The live endpoint sends one WAV header followed by the raw PCM audio from every WAV in `assets/tracks`, in filename order, then repeats the playlist. It deliberately keeps the HTTP response open and omits Content-Length. This is an experiment: support for an open-ended WAV response depends on the audio stream implementation used by the installed RadioExt build.

All playlist files must be uncompressed PCM WAV with matching channel count, sample rate and bit depth. The included generator creates 44.1 kHz, mono, 16-bit PCM files.

## 3. Point RadioExt at the live endpoint

Keep the existing station metadata structure from your installed RadioExt version. Change only the URL:

```json
"streamInfo": {
  "isStream": true,
  "streamURL": "http://127.0.0.1:18472/radio-live.wav"
}
```

Keep the old `/radio.wav` URL as a rollback option.

## 4. Verify

1. Run `py generate_test_audio.py`.
2. Run `py server.py` and leave its terminal open.
3. Temporarily point the Yandex Night FM station to `/radio-live.wav`.
4. Start Cyberpunk 2077 and listen for the tone to change from 440 Hz to 660 Hz, then repeat.
5. If it stops, stays silent, or fails to start, switch the station back to `/radio.wav` and report what happened. Do not delete the working finite endpoint.

## Limitations

- This proves only local HTTP delivery and RadioExt compatibility; it does not connect to Yandex Music.
- The live WAV endpoint is experimental and may not be accepted by every RadioExt/FM​​OD build.
- The current test playlist contains generated tones, not music.
- Keep this service running while testing the station.
