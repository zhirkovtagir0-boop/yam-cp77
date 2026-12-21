# Yandex Music Radio for Cyberpunk 2077

A Cyberpunk 2077 custom radio station backed by a user-selected Yandex Music playlist.

## Project goals

- Add a dedicated station to the in-game RadioExt radio system.
- Let the user configure a Yandex Music playlist URL.
- Keep Yandex authentication and account credentials local.
- Reuse RadioExt's existing web-stream playback path.
- Keep the integration modular, testable, and easy to install.

## Architecture

```text
Cyberpunk 2077
  └── RadioExt station (metadata.json)
        └── http://127.0.0.1:18472/radio.wav (prototype)
              └── YAM local service
                    ├── Playlist URL parser
                    ├── Yandex account/auth adapter
                    ├── Playlist metadata and queue
                    └── Authorized playback/source adapter
```

RadioExt owns in-game station registration and audio playback. YAM owns playlist integration and the local HTTP audio endpoint. We do not need to build a second in-game player.

## RadioExt station metadata

The RadioExt repository's bundled template nests stream settings under `streamInfo`. A prototype station manifest based on that template is:

```json
{
  "displayName": "Yandex Night FM",
  "fm": 107.7,
  "volume": 0.8,
  "icon": "UIIcon.alcohol_absynth",
  "customIcon": {
    "inkAtlasPath": "path\\\\to\\\\custom\\\\atlas.inkatlas",
    "inkAtlasPart": "custom_texture_part",
    "useCustom": false
  },
  "streamInfo": {
    "streamURL": "http://127.0.0.1:18472/radio.wav",
    "isStream": true
  },
  "order": []
}
```

Preserve the other fields from the template shipped with the user's installed RadioExt release. The installed template is the best reference for that release.

## Current status: local stream prototype

The first proof of concept is in [prototype/](prototype/README.md).

It includes:
- A loopback-only Python HTTP server with `/health` and `/radio.wav` endpoints.
- A standard-library script that generates a short WAV test tone.
- A RadioExt station manifest example and Windows setup instructions.

This is a finite test file, not yet a continuous playlist stream. It is intended to validate the local HTTP path and RadioExt station registration before adding Yandex integration.

## Yandex Music integration constraints

A playlist URL and an account token are not direct audio streams. Before implementing playback, verify a supported and permitted way to play audio for the selected account and confirm the exact stream format accepted by the installed RadioExt release.

Do not implement DRM circumvention or extract protected keys. If direct track streaming is not supported through an appropriate route, investigate integration with an authorized Yandex playback client and local audio capture as a separate fallback.

## Planned milestones

1. **RadioExt compatibility spike** — run the local prototype and validate station discovery/playback in-game.
2. **Yandex playlist adapter** — parse playlist URLs and retrieve playlist/track metadata.
3. **Playback feasibility** — verify the supported playback route for Yandex Music and choose the stream adapter.
4. **Game integration** — add station metadata, icon, frequency, and configuration.
5. **Reliability** — handle reconnects, unavailable tracks, queue updates, and clean shutdown.
6. **Packaging** — provide an installer, configuration guide, and troubleshooting documentation.

## Development principles

- Never commit tokens, cookies, or personal account data.
- Bind local endpoints to `127.0.0.1` by default.
- Keep secrets outside the repository in an OS-protected store where available.
- Prefer documented APIs and supported playback mechanisms.
- Do not claim compatibility until tested against the target game and mod versions.
