#!/usr/bin/env python3
"""Loopback-only HTTP audio server for the YAM RadioExt prototype."""

from __future__ import annotations

import argparse
import json
import struct
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
DEFAULT_AUDIO = ROOT / "assets" / "test.wav"
DEFAULT_TRACKS = ROOT / "assets" / "tracks"
READ_FRAMES = 8192


def wav_stream_header(params: wave._wave_params) -> bytes:
    """Build a PCM WAV header with large lengths for an open-ended HTTP stream."""
    if params.comptype != "NONE":
        raise ValueError("Only uncompressed PCM WAV tracks are supported.")
    byte_rate = params.framerate * params.nchannels * params.sampwidth
    block_align = params.nchannels * params.sampwidth
    return (
        b"RIFF"
        + struct.pack("<I", 0xFFFFFFFF)
        + b"WAVEfmt "
        + struct.pack(
            "<IHHIIHH",
            16,
            1,
            params.nchannels,
            params.framerate,
            byte_rate,
            block_align,
            params.sampwidth * 8,
        )
        + b"data"
        + struct.pack("<I", 0xFFFFFFFF)
    )


def find_compatible_tracks(tracks_dir: Path) -> tuple[list[Path], wave._wave_params | None]:
    tracks = sorted(
        path for path in tracks_dir.glob("*.wav")
        if path.is_file()
    )
    if not tracks:
        return [], None

    with wave.open(str(tracks[0]), "rb") as first:
        reference = first.getparams()

    if reference.comptype != "NONE":
        raise ValueError(f"{tracks[0].name} is not uncompressed PCM WAV.")

    for path in tracks[1:]:
        with wave.open(str(path), "rb") as current:
            params = current.getparams()
        comparable = ("nchannels", "sampwidth", "framerate", "comptype")
        if any(getattr(params, key) != getattr(reference, key) for key in comparable):
            raise ValueError(
                f"{path.name} has a different WAV format. "
                "All playlist tracks must use the same channels, bit depth and sample rate."
            )
    return tracks, reference


class Handler(BaseHTTPRequestHandler):
    server_version = "YAM-LocalStream/0.2"
    protocol_version = "HTTP/1.0"

    def do_GET(self) -> None:
        path = urlparse(self.path).path

        if path == "/health":
            body = json.dumps(
                {"status": "ok", "service": "yam-local-stream", "version": "0.2"}
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if path == "/radio.wav":
            self.serve_finite_wav()
            return

        if path == "/radio-live.wav":
            self.serve_live_playlist()
            return

        self.send_error(404, "Not found")

    def serve_finite_wav(self) -> None:
        audio_path: Path = self.server.audio_path  # type: ignore[attr-defined]
        if not audio_path.is_file():
            self.send_error(404, "Audio file not found. Run generate_test_audio.py first.")
            return

        size = audio_path.stat().st_size
        self.send_response(200)
        self.send_header("Content-Type", "audio/wav")
        self.send_header("Content-Length", str(size))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            with audio_path.open("rb") as audio:
                while chunk := audio.read(64 * 1024):
                    self.wfile.write(chunk)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def serve_live_playlist(self) -> None:
        tracks_dir: Path = self.server.tracks_dir  # type: ignore[attr-defined]
        try:
            tracks, params = find_compatible_tracks(tracks_dir)
            if not tracks or params is None:
                self.send_error(404, "No playlist WAV files found in assets/tracks.")
                return
            header = wav_stream_header(params)
        except (OSError, wave.Error, ValueError) as exc:
            self.send_error(500, str(exc))
            return

        self.send_response(200)
        self.send_header("Content-Type", "audio/wav")
        self.send_header("Cache-Control", "no-store")
        self.send_header("icy-name", "YAM Test Playlist")
        # Deliberately omit Content-Length: this response remains open as a live stream.
        self.end_headers()

        try:
            self.wfile.write(header)
            self.wfile.flush()
            while True:
                for track_path in tracks:
                    with wave.open(str(track_path), "rb") as track:
                        while True:
                            frames = track.readframes(READ_FRAMES)
                            if not frames:
                                break
                            self.wfile.write(frames)
                            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            # RadioExt disconnected or switched away from the station.
            return

    def log_message(self, fmt: str, *args: object) -> None:
        # Keep logs free of request query strings and any future credentials.
        print(f"[YAM] {self.address_string()} - request handled")


def main() -> None:
    parser = argparse.ArgumentParser(description="YAM local RadioExt stream prototype")
    parser.add_argument("--host", default="127.0.0.1", help="Bind address (loopback only)")
    parser.add_argument("--port", type=int, default=18472)
    parser.add_argument("--audio", type=Path, default=DEFAULT_AUDIO)
    parser.add_argument("--tracks-dir", type=Path, default=DEFAULT_TRACKS)
    args = parser.parse_args()

    if args.host not in {"127.0.0.1", "::1", "localhost"}:
        raise SystemExit("For safety, this prototype only binds to loopback.")
    if not 1 <= args.port <= 65535:
        raise SystemExit("Port must be between 1 and 65535.")

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    server.audio_path = args.audio.resolve()  # type: ignore[attr-defined]
    server.tracks_dir = args.tracks_dir.resolve()  # type: ignore[attr-defined]
    print(f"YAM prototype listening on http://{args.host}:{args.port}")
    print(f"Health:     http://{args.host}:{args.port}/health")
    print(f"Finite WAV: http://{args.host}:{args.port}/radio.wav")
    print(f"Live WAV:   http://{args.host}:{args.port}/radio-live.wav")
    print(f"Playlist:   {server.tracks_dir}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping YAM prototype...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
