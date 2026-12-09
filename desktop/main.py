"""Single native launch entry, including PyInstaller spawn dispatch."""

import multiprocessing

if __name__ == "__main__":
    multiprocessing.freeze_support()

import argparse
import os
import signal
import sys
from threading import Thread


def main(argv=None):
    from desktop.runtime import DesktopRuntime
    from desktop.settings import data_directory

    parser = argparse.ArgumentParser(description="AI Judge desktop application")
    parser.add_argument("--data-dir", help="Private application data directory")
    parser.add_argument(
        "--migrate", action="store_true", help="Explicitly apply existing migrations"
    )
    parser.add_argument(
        "--runtime-info", action="store_true", help="Print packaged dependency versions"
    )
    args = parser.parse_args(argv)
    if args.runtime_info:
        import importlib.metadata
        import json
        import platform

        packages = ("pywebview", "pyinstaller", "torch", "transformers", "fastapi", "psycopg")
        print(
            json.dumps(
                {
                    "platform": platform.platform(),
                    "packages": {name: importlib.metadata.version(name) for name in packages},
                }
            )
        )
        return 0
    os.umask(0o077)
    runtime = None
    server = None
    thread = None
    try:
        runtime = DesktopRuntime(data_directory(args.data_dir))
        if args.migrate:
            from alembic import command
            from alembic.config import Config

            from desktop.runtime import resource_root

            config = Config(str(resource_root() / "alembic.ini"))
            config.set_main_option("script_location", str(resource_root() / "migrations"))
            command.upgrade(config, "head")
            return 0
        import uvicorn
        import webview

        if sys.platform == "darwin":
            from desktop.macos import install_close_policy, install_window_policy

            webview_gui = "cocoa"
        elif sys.platform == "win32":
            from desktop.windows import install_close_policy, install_window_policy

            webview_gui = "edgechromium"
        else:
            raise RuntimeError("desktop_platform_not_validated")
        from desktop.server import create_desktop_app

        server = uvicorn.Server(
            uvicorn.Config(
                create_desktop_app(runtime),
                host="127.0.0.1",
                port=runtime.port,
                access_log=False,
                log_config=None,
                log_level="critical",
                timeout_graceful_shutdown=5,
            )
        )
        thread = Thread(target=server.run, kwargs={"sockets": [runtime.socket]}, daemon=True)
        thread.start()
        runtime.wait_ready(thread)
        webview.settings["ALLOW_DOWNLOADS"] = True
        webview.settings["ALLOW_FILE_URLS"] = False
        webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = False
        window = webview.create_window(
            "AI Judge",
            runtime.origin + "/",
            width=1280,
            height=800,
            min_size=(800, 600),
            text_select=True,
            zoomable=True,
        )
        install_window_policy(window, runtime)

        install_close_policy(window, runtime)

        def terminate(signum, frame):
            runtime.closing = True
            runtime.stop_worker()
            window.destroy()

        signal.signal(signal.SIGTERM, terminate)
        webview.start(gui=webview_gui, debug=False, private_mode=True)
        return 0
    except Exception as error:
        code = str(error) if str(error).startswith("desktop_") else "desktop_launch_failed"
        if runtime:
            runtime.log.error(code)
        # Do not expose raw exceptions, local paths or database URLs.
        print(code, file=sys.stderr)
        try:
            if sys.platform == "darwin":
                from AppKit import NSAlert

                alert = NSAlert.alloc().init()
                alert.setMessageText_("AI Judge 無法啟動")
                alert.setInformativeText_(
                    "已有視窗開啟，或本機設定／權限／資產需要處理。錯誤代碼：" + code
                )
                alert.addButtonWithTitle_("確定")
                alert.runModal()
        except Exception:
            pass
        return 1
    finally:
        if runtime:
            runtime.stop_worker()
        if server:
            server.should_exit = True
        if thread:
            thread.join(timeout=10)
        if runtime:
            runtime.close()


if __name__ == "__main__":
    raise SystemExit(main())
