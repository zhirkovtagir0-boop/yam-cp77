#!/usr/bin/env python3
"""Loopback-only HTTP audio server for the YAM RadioExt prototype."""

from __future__ import annotations

import argparse
import json
import shutil
import struct
import subprocess
import tempfile
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
DEFAULT_AUDIO = ROOT / "assets" / "test.wav"
DEFAULT_TRACKS = ROOT / "assets" / "tracks"
READ_FRAMES = 8192
PLAYLIST_EXTENSIONS = {".wav", ".mp3", ".flac", ".ogg", ".m4a", ".aac"}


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


def find_compatible_wav_tracks(tracks_dir: Path) -> tuple[list[Path], wave._wave_params | None]:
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
                "All live WAV tracks must use the same channels, bit depth and sample rate."
            )
    return tracks, reference


def find_playlist_tracks(tracks_dir: Path) -> list[Path]:
    return sorted(
        path for path in tracks_dir.iterdir()
        if path.is_file() and path.suffix.lower() in PLAYLIST_EXTENSIONS
    ) if tracks_dir.is_dir() else []


def ffconcat_quote(path: Path) -> str:
    """Quote a local path for FFmpeg's concat demuxer."""
    value = path.resolve().as_posix()
    return "'" + value.replace("'", "'\\''") + "'"


class Handler(BaseHTTPRequestHandler):
    server_version = "YAM-LocalStream/0.3"
    protocol_version = "HTTP/1.0"

    def do_GET(self) -> None:
        path = urlparse(self.path).path

        if path == "/health":
            body = json.dumps(
                {"status": "ok", "service": "yam-local-stream", "version": "0.3"}
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if path == "/playlist.json":
            self.serve_playlist_json()
            return

        if path == "/radio.wav":
            self.serve_finite_wav()
            return

        if path == "/radio-live.wav":
            self.serve_live_wav()
            return

        if path == "/radio-live.mp3":
            self.serve_live_mp3()
            return

        self.send_error(404, "Not found")

    def serve_playlist_json(self) -> None:
        tracks_dir: Path = self.server.tracks_dir  # type: ignore[attr-defined]
        tracks = find_playlist_tracks(tracks_dir)
        body = json.dumps(
            {
                "service": "yam-local-stream",
                "version": "0.3",
                "count": len(tracks),
                "tracks": [
                    {"index": index + 1, "title": path.stem, "file": path.name}
                    for index, path in enumerate(tracks)
                ],
            },
            ensure_ascii=False,
            indent=2,
        ).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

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
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass

    def serve_live_wav(self) -> None:
        tracks_dir: Path = self.server.tracks_dir  # type: ignore[attr-defined]
        try:
            tracks, params = find_compatible_wav_tracks(tracks_dir)
            if not tracks or params is None:
                self.send_error(404, "No compatible WAV playlist files found in assets/tracks.")
                return
            header = wav_stream_header(params)
        except (OSError, wave.Error, ValueError) as exc:
            self.send_error(500, str(exc))
            return

        self.send_response(200)
        self.send_header("Content-Type", "audio/wav")
        self.send_header("Cache-Control", "no-store")
        self.send_header("icy-name", "YAM Test Playlist")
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
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            return

    def serve_live_mp3(self) -> None:
        tracks_dir: Path = self.server.tracks_dir  # type: ignore[attr-defined]
        ffmpeg: str | None = self.server.ffmpeg_path  # type: ignore[attr-defined]
        tracks = find_playlist_tracks(tracks_dir)
        if not tracks:
            self.send_error(404, "No supported playlist files found in assets/tracks.")
            return
        if not ffmpeg:
            self.send_error(
                503,
                "FFmpeg was not found. Install FFmpeg and add ffmpeg.exe to PATH, "
                "or start the server with --ffmpeg PATH."
            )
            return

        playlist_file: Path | None = None
        process: subprocess.Popen[bytes] | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", suffix=".ffconcat",
                prefix="yam-playlist-", delete=False
            ) as playlist:
                playlist.write("ffconcat version 1.0\n")
                for track_path in tracks:
                    playlist.write(f"file {ffconcat_quote(track_path)}\n")
                playlist_file = Path(playlist.name)

            command = [
                ffmpeg,
                "-hide_banner", "-loglevel", "error",
                "-re", "-stream_loop", "-1",
                "-f", "concat", "-safe", "0", "-i", str(playlist_file),
                "-vn", "-c:a", "libmp3lame", "-b:a", "192k",
                "-f", "mp3", "pipe:1",
            ]
            process = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                bufsize=0,
            )
            if process.poll() is not None or process.stdout is None:
                self.send_error(500, "FFmpeg could not start the audio stream.")
                return

            self.send_response(200)
            self.send_header("Content-Type", "audio/mpeg")
            self.send_header("Cache-Control", "no-store")
            self.send_header("icy-name", "YAM Local Playlist")
            # Deliberately omit Content-Length for a continuous live stream.
            self.end_headers()

            while True:
                chunk = process.stdout.read(16 * 1024)
                if not chunk:
                    break
                self.wfile.write(chunk)
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            # A station change or client disconnect ends this per-client FFmpeg process.
            pass
        finally:
            if process is not None:
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
                if process.stdout is not None:
                    process.stdout.close()
            if playlist_file is not None:
                playlist_file.unlink(missing_ok=True)

    def log_message(self, fmt: str, *args: object) -> None:
        # Keep logs free of request query strings and any future credentials.
        print(f"[YAM] {self.address_string()} - request handled")


def main() -> None:
    parser = argparse.ArgumentParser(description="YAM local RadioExt stream prototype")
    parser.add_argument("--host", default="127.0.0.1", help="Bind address (loopback only)")
    parser.add_argument("--port", type=int, default=18472)
    parser.add_argument("--audio", type=Path, default=DEFAULT_AUDIO)
    parser.add_argument("--tracks-dir", type=Path, default=DEFAULT_TRACKS)
    parser.add_argument("--ffmpeg", default="ffmpeg", help="FFmpeg executable or full path")
    args = parser.parse_args()

    if args.host not in {"127.0.0.1", "::1", "localhost"}:
        raise SystemExit("For safety, this prototype only binds to loopback.")
    if not 1 <= args.port <= 65535:
        raise SystemExit("Port must be between 1 and 65535.")

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    server.audio_path = args.audio.resolve()  # type: ignore[attr-defined]
    server.tracks_dir = args.tracks_dir.resolve()  # type: ignore[attr-defined]
    server.ffmpeg_path = shutil.which(args.ffmpeg)  # type: ignore[attr-defined]
    print(f"YAM prototype listening on http://{args.host}:{args.port}")
    print(f"Health:       http://{args.host}:{args.port}/health")
    print(f"Playlist API: http://{args.host}:{args.port}/playlist.json")
    print(f"Finite WAV:   http://{args.host}:{args.port}/radio.wav")
    print(f"Live WAV:     http://{args.host}:{args.port}/radio-live.wav")
    print(f"Live MP3:     http://{args.host}:{args.port}/radio-live.mp3")
    print(f"Playlist:     {server.tracks_dir}")
    if server.ffmpeg_path:
        print(f"FFmpeg:       {server.ffmpeg_path}")
    else:
        print("FFmpeg:       not found (MP3 endpoint disabled; WAV endpoints still work)")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping YAM prototype...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
