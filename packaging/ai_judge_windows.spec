# Native Windows onedir executable; build only on Windows x64.
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata

# PyInstaller injects SPECPATH, Analysis, PYZ, EXE and COLLECT into spec files.
root = Path(SPECPATH).parent  # noqa: F821
extra = root / "build/release-metadata"
models = ("transformers.models.auto", "transformers.models.qwen2", "transformers.models.qwen3")
hidden = collect_submodules("ai_judge") + collect_submodules("desktop")
hidden += collect_submodules(
    "transformers",
    filter=lambda name: not name.startswith(
        ("transformers.models.", "transformers.commands", "transformers.cli")
    )
    or name.startswith(models),
)
hidden += [
    "psycopg_binary",
    "uvicorn.logging",
    "uvicorn.loops.asyncio",
    "uvicorn.protocols.http.h11_impl",
    "uvicorn.lifespan.on",
    "webview.platforms.winforms",
    "webview.platforms.edgechromium",
]
data = [
    (str(root / "frontend/dist"), "frontend/dist"),
    (str(root / "migrations"), "migrations"),
    (str(root / "alembic.ini"), "."),
    (str(extra), "release-metadata"),
]
for package in ["transformers", "webview"]:
    data += collect_data_files(package)
for package in [
    "torch",
    "transformers",
    "accelerate",
    "safetensors",
    "tokenizers",
    "huggingface-hub",
    "pywebview",
    "pyinstaller",
    "fastapi",
    "psycopg",
    "numpy",
    "tqdm",
    "regex",
    "filelock",
    "requests",
    "packaging",
    "pyyaml",
]:
    try:
        data += copy_metadata(package)
    except Exception:
        if package != "requests":
            raise

a = Analysis(  # noqa: F821
    [str(root / "desktop/main.py")],
    pathex=[str(root)],
    binaries=[],
    datas=data,
    hiddenimports=hidden,
    excludes=[
        "pytest",
        "IPython",
        "matplotlib",
        "tensorflow",
        "torchaudio",
        "torchvision",
        "scipy",
        "pandas",
        "sklearn",
        "notebook",
        "tkinter",
    ],
    noarchive=False,
)
pyz = PYZ(a.pure)  # noqa: F821
exe = EXE(  # noqa: F821
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="AI Judge",
    debug=False,
    strip=False,
    upx=False,
    console=False,
    icon=str(extra / "icon.ico"),
)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name="AI Judge")  # noqa: F821
