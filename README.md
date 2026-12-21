# Yandex Music Radio for Cyberpunk 2077

A Cyberpunk 2077 radio station backed by a user-selected Yandex Music playlist.

## Project goals

- Add a dedicated station to the in-game radio system.
- Let the user configure a Yandex Music playlist URL.
- Keep Yandex authentication and account credentials local.
- Reuse the game's existing radio playback path through a supported RadioExt integration.
- Keep the integration modular, testable, and easy to install.

## Architecture

```text
Cyberpunk 2077
  └── RadioExt station
        └── Local audio source (localhost)
              └── YAM service
                    ├── Playlist URL parser
                    ├── Yandex authentication adapter
                    ├── Playlist metadata and queue
                    └── Playback/source adapter
```

The game mod owns station registration and game-facing configuration. The local service owns playlist integration and any account interaction. The local service must bind to loopback only; credentials must never be committed to this repository or exposed in logs.

## Important implementation constraint

A playlist URL and an account token are not direct audio streams. Before implementing playback, verify a supported and permitted way to obtain playable audio for the selected account and confirm the exact stream format accepted by the installed RadioExt version. Do not implement DRM circumvention or extract protected keys.

## Planned milestones

1. **Compatibility spike** — verify the installed RadioExt version, station manifest format, accepted stream formats, and localhost playback.
2. **Playlist adapter** — parse supported Yandex playlist URLs and retrieve playlist metadata.
3. **Playback adapter** — implement a supported playback path and expose it to the game radio.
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

Early development. The repository currently contains the project overview; compatibility research and the first proof of concept are next.
