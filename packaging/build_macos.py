"""Reproducible native build steps, pinned dependencies, explicit resources only."""

import argparse
import hashlib
import importlib.metadata as metadata
import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def command(args):
    subprocess.run(args, cwd=ROOT, check=True)


def make_icon(directory):
    import AppKit as A

    iconset = directory / "icon.iconset"
    iconset.mkdir(exist_ok=True)
    for size in (16, 32, 128, 256, 512):
        for scale in (1, 2):
            pixels = size * scale
            image = A.NSImage.alloc().initWithSize_((512, 512))
            image.lockFocus()
            A.NSColor.colorWithRed_green_blue_alpha_(54 / 255, 89 / 255, 183 / 255, 1).set()
            A.NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(
                ((24, 24), (464, 464)), 100, 100
            ).fill()
            A.NSColor.whiteColor().set()
            path = A.NSBezierPath.bezierPath()
            path.moveToPoint_((256, 418))
            for point in [(386, 362), (386, 260), (256, 89), (126, 260), (126, 362)]:
                path.lineToPoint_(point)
            path.closePath()
            path.setLineWidth_(20)
            path.stroke()
            check = A.NSBezierPath.bezierPath()
            check.moveToPoint_((193, 260))
            check.lineToPoint_((235, 216))
            check.lineToPoint_((323, 314))
            check.setLineWidth_(24)
            check.stroke()
            image.unlockFocus()
            make_bitmap = getattr(
                A.NSBitmapImageRep.alloc(),
                "initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_"
                "hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel_",
            )
            bitmap = make_bitmap(
                None, pixels, pixels, 8, 4, True, False, A.NSDeviceRGBColorSpace, 0, 0
            )
            A.NSGraphicsContext.saveGraphicsState()
            A.NSGraphicsContext.setCurrentContext_(
                A.NSGraphicsContext.graphicsContextWithBitmapImageRep_(bitmap)
            )
            image.drawInRect_fromRect_operation_fraction_(
                ((0, 0), (pixels, pixels)), ((0, 0), (512, 512)), A.NSCompositingOperationCopy, 1
            )
            A.NSGraphicsContext.restoreGraphicsState()
            name = f"icon_{size}x{size}" + ("@2x" if scale == 2 else "") + ".png"
            bitmap.representationUsingType_properties_(
                A.NSBitmapImageFileTypePNG, {}
            ).writeToFile_atomically_(str(iconset / name), True)
    command(["iconutil", "-c", "icns", str(iconset), "-o", str(directory / "icon.icns")])
    shutil.rmtree(iconset)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--revision", required=True, help="Auditable Git commit/tree used for this build"
    )
    args = parser.parse_args()
    if sys.platform != "darwin" or platform.machine() != "arm64" or sys.version_info[:2] != (3, 12):
        raise SystemExit("Build requires native macOS arm64 Python 3.12")
    packages = {d.metadata["Name"]: d.version for d in metadata.distributions()}
    for name, version in [
        ("pywebview", "6.2.1"),
        ("pyinstaller", "6.22.3"),
        ("torch", "2.15.0"),
        ("transformers", "5.24.1"),
    ]:
        if metadata.version(name) != version:
            raise SystemExit("Install packaging/requirements-macos.lock")
    command(["npm", "ci", "--prefix", "frontend"])
    for task in ["typecheck", "lint", "build"]:
        command(["npm", "--prefix", "frontend", "run", task])
    extra = ROOT / "build/release-metadata"
    extra.mkdir(parents=True, exist_ok=True)
    make_icon(extra)
    (extra / "build.json").write_text(
        json.dumps(
            {
                "version": "0.1.0-e2e1d",
                "revision": args.revision,
                "platform": platform.platform(),
                "python": sys.version,
                "packages": packages,
            },
            indent=2,
        )
    )
    licenses = extra / "licenses"
    licenses.mkdir(exist_ok=True)
    notices = []
    for dist in metadata.distributions():
        name = dist.metadata["Name"]
        license_text = (
            dist.metadata.get("License-Expression")
            or dist.metadata.get("License")
            or "See package license files"
        )
        notices.append(f"{name} {dist.version}\n{license_text}\n")
        for file in dist.files or []:
            if ".." not in file.parts and any(
                part.lower().startswith(("license", "copying", "notice")) for part in file.parts
            ):
                source = Path(dist.locate_file(file))
                if source.is_file():
                    dest = licenses / name / str(file)
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, dest)
    (extra / "THIRD_PARTY_NOTICES.txt").write_text("\n".join(notices))
    shutil.copyfile(ROOT / "packaging/PORTABLE_README.md", extra / "READ_ME.md")
    command(
        [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "packaging/ai_judge.spec"]
    )
    archive = ROOT / "dist/AI-Judge-0.1.0-e2e1d-macos-arm64.zip"
    command(
        [
            "ditto",
            "-c",
            "-k",
            "--sequesterRsrc",
            "--keepParent",
            str(ROOT / "dist/AI Judge.app"),
            str(archive),
        ]
    )
    digest = hashlib.file_digest(archive.open("rb"), "sha256").hexdigest()
    archive.with_suffix(".zip.sha256").write_text(digest + "  " + archive.name + "\n")
    print(str(archive))


if __name__ == "__main__":
    main()
