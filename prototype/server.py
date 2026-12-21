#!/usr/bin/env python3
"""Minimal loopback-only audio server for the YAM RadioExt prototype."""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
DEFAULT_AUDIO = ROOT / "assets" / "test.wav"


class Handler(BaseHTTPRequestHandler):
    server_version = "YAM-LocalStream/0.1"

    def do_GET(self) -> None:
        path = urlparse(self.path).path

        if path == "/health":
            body = json.dumps(
                {"status": "ok", "service": "yam-local-stream", "version": "0.1"}
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if path == "/radio.wav":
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
            return

        self.send_error(404, "Not found")

    def log_message(self, fmt: str, *args: object) -> None:
        # Keep logs free of request query strings and any future credentials.
        print(f"[YAM] {self.address_string()} - {fmt % args}")


def main() -> None:
    parser = argparse.ArgumentParser(description="YAM local RadioExt stream prototype")
    parser.add_argument("--host", default="127.0.0.1", help="Bind address (loopback only)")
    parser.add_argument("--port", type=int, default=18472)
    parser.add_argument("--audio", type=Path, default=DEFAULT_AUDIO)
    args = parser.parse_args()

    if args.host not in {"127.0.0.1", "::1", "localhost"}:
        raise SystemExit("For safety, this prototype only binds to loopback.")
    if not 1 <= args.port <= 65535:
        raise SystemExit("Port must be between 1 and 65535.")

    server = ThreadingHTTPServer((args.host, args.port), Handler)
    server.audio_path = args.audio.resolve()  # type: ignore[attr-defined]
    print(f"YAM prototype listening on http://{args.host}:{args.port}")
    print(f"Health: http://{args.host}:{args.port}/health")
    print(f"Radio:  http://{args.host}:{args.port}/radio.wav")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping YAM prototype...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
