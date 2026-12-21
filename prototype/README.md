# YAM local stream prototype

This is the first compatibility test between a local HTTP audio endpoint and RadioExt. It does not connect to Yandex Music yet.

## Requirements

- Windows 10/11
- Python 3.10+ (no third-party packages)
- Cyberpunk 2077 with CET, RED4ext and RadioExt installed

## 1. Generate a test audio file

Open a terminal in this folder and run:

```powershell
py generate_test_audio.py
```

This creates `assets/test.wav`. The generated file is ignored by Git.

## 2. Start the local server

```powershell
py server.py
```

The service binds to `127.0.0.1` only.

- Health check: http://127.0.0.1:18472/health
- Audio stream: http://127.0.0.1:18472/radio.wav

The audio endpoint serves a finite WAV file for the initial compatibility check. It is not yet a continuous playlist stream.

## 3. Add the RadioExt station

Create a station folder, for example:

`Cyberpunk 2077/bin/x64/plugins/cyber_engine_tweaks/mods/radioExt/radios/YandexNightFM/`

Put this `metadata.json` in that folder:

```json
{
  "displayName": "Yandex Night FM",
  "fm": 107.7,
  "volume": 0.8,
  "icon": "default",
  "isStream": true,
  "streamURL": "http://127.0.0.1:18472/radio.wav"
}
```

RadioExt's current README documents `isStream` and `streamURL` as top-level station properties. If your installed release includes a template `metadata.json`, preserve its other required fields and add these two properties at the root.

## 4. Verify

1. Open http://127.0.0.1:18472/health in a browser; expect a small JSON status response.
2. Open http://127.0.0.1:18472/radio.wav; the browser should recognize a WAV audio file.
3. Start Cyberpunk 2077 and select Yandex Night FM in the radio wheel.
4. Check the CET console for RadioExt warnings if the station does not appear or play.

## Limitations

- This proves only local HTTP delivery and RadioExt compatibility; it does not prove Yandex Music playback.
- The WAV file is finite and will end. Continuous streaming, playlist sequencing, metadata and Yandex account integration are later milestones.
- Keep this service running while testing the station.
