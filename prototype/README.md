# YAM local stream prototype

This is a local compatibility test between an HTTP audio endpoint and RadioExt. It does not connect to Yandex Music yet.

## Requirements

- Windows 10/11
- Python 3.10+ (no third-party Python packages)
- Cyberpunk 2077 with CET, RED4ext and RadioExt installed
- FFmpeg on PATH for the optional MP3 endpoint

## 1. Generate test audio

Open a terminal in this folder and run:

```powershell
py generate_test_audio.py
```

This creates:

- `assets/test.wav` — the original 12-second finite test tone.
- `assets/tracks/01-tone-440.wav` and `02-tone-660.wav` — two 5-second tracks for the live playlist test.

Generated WAV files are ignored by Git.

## 2. Add playlist tracks

Put audio files in `assets/tracks`. Files are played in alphabetical filename order. Supported formats for the MP3 endpoint are WAV, MP3, FLAC, OGG, M4A and AAC, provided the installed FFmpeg build can decode them.

Use filename prefixes to control order, for example:

```text
01-intro.mp3
02-track-name.flac
03-another-track.wav
```

## 3. Start the local server

```powershell
py server.py
```

The service binds to `127.0.0.1` only.

- Health check: http://127.0.0.1:18472/health
- Playlist metadata: http://127.0.0.1:18472/playlist.json
- Finite compatibility test: http://127.0.0.1:18472/radio.wav
- Continuous WAV playlist: http://127.0.0.1:18472/radio-live.wav
- Continuous MP3 playlist: http://127.0.0.1:18472/radio-live.mp3

The WAV endpoint sends one WAV header followed by raw PCM from compatible WAV files, then repeats the playlist. All WAV tracks must share channels, sample rate and bit depth.

The MP3 endpoint uses FFmpeg to decode the playlist, concatenate it and encode one continuous MP3 stream. It supports mixed input formats that the installed FFmpeg build can decode. FFmpeg is optional: without it, the WAV endpoints and playlist JSON still work.

## 4. Point RadioExt at a stream

Keep the existing station metadata structure from your installed RadioExt version. Change only the URL.

For WAV:

```json
"streamInfo": {
  "isStream": true,
  "streamURL": "http://127.0.0.1:18472/radio-live.wav"
}
```

For the MP3 experiment:

```json
"streamInfo": {
  "isStream": true,
  "streamURL": "http://127.0.0.1:18472/radio-live.mp3"
}
```

Keep the known-working `/radio.wav` URL as a rollback option. Test the MP3 endpoint separately; do not assume it works in the game until verified.

## 5. Verify

1. Run `py server.py`.
2. Open `http://127.0.0.1:18472/health` and confirm version `0.3`.
3. Open `http://127.0.0.1:18472/playlist.json` and confirm the track list.
4. Keep the current WAV URL first and verify the already-working station still plays.
5. If FFmpeg is installed, temporarily change the station URL to `/radio-live.mp3` and test it in Cyberpunk 2077.
6. If MP3 fails, switch back to `/radio-live.wav`; the WAV endpoint remains independent.

## Limitations and next integration step

- This proves local HTTP delivery and RadioExt compatibility only; it does not connect to Yandex Music.
- The MP3 endpoint is a new compatibility experiment and needs an in-game test.
- The playlist JSON lists files and order; it does not yet report the exact currently audible track.
- Yandex Music account integration is not implemented. The next step is to identify an official, permitted playback/control route. Do not paste passwords, cookies, OAuth tokens or other account secrets into the project or chat. No DRM circumvention or extraction of protected stream keys is planned.
- Keep this service running while testing the station.
