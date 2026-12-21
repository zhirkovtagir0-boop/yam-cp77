# Yandex Music Radio for Cyberpunk 2077

A Cyberpunk 2077 radio station backed by a user-selected Yandex Music playlist.

## Project goals

- Add a dedicated station to the in-game radio system.
- Let the user configure a Yandex Music playlist URL.
- Keep Yandex authentication and account credentials local.
- Reuse RadioExt's existing web-stream playback path.
- Keep the integration modular, testable, and easy to install.

## Architecture

```text
Cyberpunk 2077
  └── RadioExt station (metadata.json)
        └── http://127.0.0.1:<port>/radio.mp3
              └── YAM local service
                    ├── Playlist URL parser
                    ├── Yandex account/auth adapter
                    ├── Playlist metadata and queue
                    └── Playback/source adapter
```

RadioExt owns in-game station registration and audio playback. YAM owns playlist integration and the local HTTP audio endpoint. We do not need to build a second in-game player.

A RadioExt stream station is expected to use its normal stream metadata, conceptually:

```json
{
  "displayName": "Yandex Night FM",
  "fm": 107.7,
  "volume": 0.8,
  "icon": "default",
  "streamInfo": {
    "isStream": true,
    "streamURL": "http://127.0.0.1:18472/radio.mp3"
  }
}
```

The exact schema and supported stream behavior must be checked against the installed RadioExt release before packaging.

## Local service responsibilities

- Parse supported Yandex playlist URLs.
- Retrieve playlist and track metadata.
- Maintain playback order and handle playlist updates.
- Provide an audio source compatible with RadioExt.
- Expose a small local status/control API only if needed by the settings UI.

The service must bind to loopback only. Credentials must never be committed to this repository or exposed in logs.

## Important implementation constraint

A playlist URL and an account token are not direct audio streams. Before implementing playback, verify a supported and permitted way to obtain playable audio for the selected account and confirm the exact stream format accepted by the installed RadioExt version. Do not implement DRM circumvention or extract protected keys. If direct track streaming is not supported through an appropriate route, investigate integration with an authorized Yandex playback client and local audio capture as a separate fallback.

## Planned milestones

1. **RadioExt compatibility spike** — validate the station manifest and test a local HTTP stream in-game.
2. **Yandex playlist adapter** — parse playlist URLs and retrieve metadata.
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

## Status

Initial project documentation committed. Next: a minimal local-stream proof of concept and RadioExt compatibility test.
