"""Reproducible Windows x64 onedir build; execute this script on Windows."""

import argparse
import hashlib
import importlib.metadata as metadata
import json
import platform
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def command(args):
    subprocess.run(args, cwd=ROOT, check=True)


def png(width, height):
    pixels = bytearray()
    for y in range(height):
        pixels.append(0)
        for x in range(width):
            edge = x < width // 6 or x >= width * 5 // 6 or y < width // 8
            check = width * 3 // 8 < x < width * 5 // 8 and width * 3 // 8 < y < width * 5 // 8
            pixels.extend((54, 89, 183, 255) if edge or not check else (255, 255, 255, 255))

    def chunk(kind, payload):
        return (
            struct.pack(">I", len(payload))
            + kind
            + payload
            + struct.pack(">I", zlib.crc32(kind + payload))
        )

    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(bytes(pixels), 9))
        + chunk(b"IEND", b"")
    )


def make_icon(directory):
    images = [(16, png(16, 16)), (32, png(32, 32)), (48, png(48, 48)), (256, png(256, 256))]
    header = struct.pack("<HHH", 0, 1, len(images))
    offset = 6 + 16 * len(images)
    entries = bytearray()
    body = bytearray()
    for size, image in images:
        entries.extend(
            struct.pack(
                "<BBBBHHII",
                size if size < 256 else 0,
                size if size < 256 else 0,
                0,
                0,
                1,
                32,
                len(image),
                offset,
            )
        )
        body.extend(image)
        offset += len(image)
    (directory / "icon.ico").write_bytes(header + entries + body)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--revision", required=True, help="Auditable Git commit/tree used for this build"
    )
    args = parser.parse_args()
    if sys.platform != "win32" or platform.machine().lower() not in {"amd64", "x86_64", "arm64"}:
        raise SystemExit("Build requires native Windows x64 or arm64 Python 3.12")
    if sys.version_info[:2] != (3, 12):
        raise SystemExit("Build requires Python 3.12")
    for name, version in [("pywebview", "6.2.1"), ("pyinstaller", "6.22.3")]:
        if metadata.version(name) != version:
            raise SystemExit("Install packaging/requirements-windows.lock")
    command(["npm.cmd", "ci", "--prefix", "frontend"])
    for task in ["typecheck", "lint", "build"]:
        command(["npm.cmd", "--prefix", "frontend", "run", task])
    extra = ROOT / "build/release-metadata"
    extra.mkdir(parents=True, exist_ok=True)
    make_icon(extra)
    packages = {d.metadata["Name"]: d.version for d in metadata.distributions()}
    (extra / "build.json").write_text(
        json.dumps(
            {
                "version": "0.1.0-e2e1d",
                "revision": args.revision,
                "platform": platform.platform(),
                "python": sys.version,
                "packages": packages,
                "webview_runtime": "Microsoft Edge WebView2 Runtime (external prerequisite)",
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    shutil.copyfile(ROOT / "packaging/PORTABLE_README_WINDOWS.md", extra / "READ_ME.md")
    command(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--clean",
            "packaging/ai_judge_windows.spec",
        ]
    )
    archive = ROOT / "dist/AI-Judge-0.1.0-e2e1d-windows.zip"
    shutil.make_archive(str(archive.with_suffix("")), "zip", ROOT / "dist", "AI Judge")
    digest = hashlib.file_digest(archive.open("rb"), "sha256").hexdigest()
    archive.with_suffix(".zip.sha256").write_text(
        digest + "  " + archive.name + "\n", encoding="utf-8"
    )
    print(str(archive))


if __name__ == "__main__":
    main()
