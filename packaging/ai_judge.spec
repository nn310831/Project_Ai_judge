# Native onedir .app; explicit resource allowlist excludes local data and credentials.
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata

root = Path(SPECPATH).parent
extra = root / 'build/release-metadata'
models = ('transformers.models.auto', 'transformers.models.qwen2', 'transformers.models.qwen3')
hidden = collect_submodules('ai_judge') + collect_submodules('desktop')
hidden += collect_submodules('transformers', filter=lambda name:
    not name.startswith(('transformers.models.', 'transformers.commands', 'transformers.cli'))
    or name.startswith(models))
hidden += ['psycopg_binary', 'uvicorn.logging', 'uvicorn.loops.asyncio',
           'uvicorn.protocols.http.h11_impl', 'uvicorn.lifespan.on', 'webview.platforms.cocoa']
data = [
    (str(root / 'frontend/dist'), 'frontend/dist'),
    (str(root / 'migrations'), 'migrations'), (str(root / 'alembic.ini'), '.'),
    (str(root / 'packaging/assets/icon.svg'), 'packaging/assets'),
    (str(extra), 'release-metadata'),
]
for package in ['transformers', 'webview']:
    data += collect_data_files(package)
for package in ['torch', 'transformers', 'accelerate', 'safetensors', 'tokenizers',
                'huggingface-hub', 'pywebview', 'pyinstaller', 'fastapi', 'psycopg',
                'numpy', 'tqdm', 'regex', 'filelock', 'requests', 'packaging', 'pyyaml']:
    try:
        data += copy_metadata(package)
    except Exception:
        if package != 'requests':
            raise

a = Analysis([str(root / 'desktop/main.py')], pathex=[str(root)],
             binaries=[], datas=data, hiddenimports=hidden,
             excludes=['pytest', 'IPython', 'matplotlib', 'tensorflow', 'torchaudio',
                       'torchvision', 'scipy', 'pandas', 'sklearn', 'notebook', 'tkinter'],
             noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='AI Judge',
          debug=False, strip=False, upx=False, console=False, target_arch='arm64',
          codesign_identity=None, entitlements_file=None)
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name='AI Judge')
app = BUNDLE(coll, name='AI Judge.app', icon=str(extra / 'icon.icns'),
             bundle_identifier='org.aijudge.research', version='0.1.0',
             info_plist={'NSHighResolutionCapable': True,
                         'NSAppTransportSecurity': {'NSAllowsLocalNetworking': True}})
