"""Same-origin desktop gateway. Cookie auth is confined to this composition."""

import asyncio
import secrets
from contextlib import AsyncExitStack, asynccontextmanager
from http.cookies import SimpleCookie
from pathlib import Path

import sqlalchemy as sa
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from desktop import VERSION
from desktop.runtime import resource_root
from desktop.settings import DesktopSettings, load_settings, save_settings


async def database_ready(runtime):
    if not runtime.backend:
        return False

    def check():
        from ai_judge.storage.tables import SCHEMA_REVISION

        try:
            with runtime.backend.state.database.transaction() as c:
                return c.execute(
                    sa.text("SELECT version_num FROM alembic_version")
                ).scalar_one() == (SCHEMA_REVISION)
        except Exception:
            return False

    return await asyncio.to_thread(check)


class DesktopSecurity:
    def __init__(self, app, runtime):
        self.app, self.runtime = app, runtime

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        rt = self.runtime
        headers = dict(scope["headers"])
        expected_host = f"127.0.0.1:{rt.port}".encode()
        origin = headers.get(b"origin")
        if (
            sum(k == b"host" for k, _ in scope["headers"]) != 1
            or headers.get(b"host") != expected_host
            or (origin is not None and origin != rt.origin.encode())
            or headers.get(b"sec-fetch-site") == b"cross-site"
        ):
            return await JSONResponse({"error": "desktop_origin_rejected"}, 403)(
                scope, receive, send
            )
        path, method = scope["path"], scope["method"]
        bootstrap = (
            path == "/"
            and method == "GET"
            and secrets.compare_digest(
                headers.get(b"x-ai-judge-bootstrap", b""), rt.bootstrap.encode()
            )
        )
        probe = (
            path == "/desktop/ready"
            and method == "GET"
            and secrets.compare_digest(headers.get(b"x-ai-judge-probe", b""), rt.bootstrap.encode())
        )
        cookie = SimpleCookie()
        try:
            cookie.load(headers.get(b"cookie", b"").decode("latin1"))
            session = cookie[rt.cookie].value if rt.cookie in cookie else ""
        except Exception:
            session = ""
        authenticated = secrets.compare_digest(session, rt.token)
        public = path == "/" or path.startswith("/assets/") or path == "/favicon.svg"
        if not (authenticated or bootstrap or probe or public):
            return await JSONResponse({"error": "unauthorized"}, 401)(scope, receive, send)
        if method not in {"GET", "HEAD"}:
            if (
                not authenticated
                or origin != rt.origin.encode()
                or headers.get(b"x-ai-judge-desktop") != b"1"
            ):
                return await JSONResponse({"error": "desktop_csrf_rejected"}, 403)(
                    scope, receive, send
                )
            if rt.closing:
                return await JSONResponse({"error": "desktop_shutting_down"}, 503)(
                    scope, receive, send
                )
        # Preserve existing bearer dependencies inside the private desktop process only.
        # Client supplied Authorization is never accepted as desktop authorization.
        scope = dict(scope)
        scope["headers"] = [
            (k, v)
            for k, v in scope["headers"]
            if k not in {b"authorization", b"x-ai-judge-bootstrap", b"x-ai-judge-probe"}
        ]
        if authenticated:
            scope["headers"].append((b"authorization", b"Bearer " + rt.token.encode()))

        async def secure_send(message):
            if message["type"] == "http.response.start":
                message = dict(message)
                extra = [
                    (b"cache-control", b"no-store"),
                    (b"x-content-type-options", b"nosniff"),
                    (b"referrer-policy", b"no-referrer"),
                    (b"x-frame-options", b"DENY"),
                    (
                        b"content-security-policy",
                        (
                            "default-src 'none'; script-src 'self'; style-src 'self'; "
                            "img-src 'self' data:; font-src 'self'; connect-src 'self'; "
                            "base-uri 'none'; form-action 'self'; frame-ancestors 'none'; "
                            "object-src 'none'"
                        ).encode(),
                    ),
                ]
                if bootstrap:
                    extra.append(
                        (
                            b"set-cookie",
                            (f"{rt.cookie}={rt.token}; Path=/; HttpOnly; SameSite=Strict").encode(),
                        )
                    )
                message["headers"] = list(message.get("headers", [])) + extra
            await send(message)

        try:
            await self.app(scope, receive, secure_send)
        except Exception:
            rt.log.error("desktop_request_failed")
            raise


class Dispatch:
    def __init__(self, app, runtime):
        self.app, self.runtime = app, runtime

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and (
            scope["path"].startswith(("/api/", "/health/")) or scope["path"] == "/openapi.json"
        ):
            if not self.runtime.backend:
                return await JSONResponse({"error": "desktop_backend_not_ready"}, 503)(
                    scope, receive, send
                )
            return await self.runtime.backend(scope, receive, send)
        return await self.app(scope, receive, send)


def create_desktop_app(runtime):
    stack = AsyncExitStack()

    @asynccontextmanager
    async def lifespan(app):
        if runtime.settings.database_url and not runtime.settings_error:
            from ai_judge.main import create_app

            backend = create_app()
            try:
                await stack.enter_async_context(backend.router.lifespan_context(backend))
                # Keep synthetic Path A identities available for local verification.
                # They remain disabled and still require the per-run mock opt-in.
                backend.state.gpt_store.ensure_mock_default()
                backend.state.claude_store.ensure_mock_default()
                backend.state.rubric_store.import_existing(
                    (backend.state.gpt_store, backend.state.claude_store)
                )
                runtime.backend = backend
                runtime.backend_error = None
            except Exception:
                runtime.backend_error = "desktop_backend_configuration_invalid"
                runtime.log.error(runtime.backend_error)
        if await database_ready(runtime):
            runtime.start_worker()
        try:
            yield
        finally:
            await asyncio.to_thread(runtime.stop_worker)
            await stack.aclose()

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    assets = resource_root() / "frontend/dist"

    @app.get("/desktop/ready")
    async def ready():
        return {"instance": runtime.instance, "status": "ready", "version": VERSION}

    @app.get("/desktop/session")
    async def session():
        return {"desktop": True, "version": VERSION}

    @app.get("/desktop/status")
    async def status():
        db_ready = await database_ready(runtime)
        return {
            "version": VERSION,
            "database": "ready" if db_ready else "unavailable_or_migration_required",
            "backend": "ready" if runtime.backend else runtime.backend_error,
            "worker": runtime.worker_status(),
            "settings_error": runtime.settings_error,
            "restart_required": runtime.restart_required,
            "model_directory_present": bool(
                runtime.settings.model_dir
                and (Path(runtime.settings.model_dir).expanduser() / "config.json").is_file()
            ),
            "formal_validation": "pending_target_hardware_and_weights",
        }

    @app.post("/desktop/retry")
    async def retry():
        if await database_ready(runtime):
            runtime.start_worker()
        return await status()

    @app.get("/desktop/settings")
    async def settings():
        try:
            return load_settings(runtime.directory).public()
        except (ValueError, OSError):
            return DesktopSettings().public()

    @app.post("/desktop/settings")
    async def configure(request: Request):
        if len(await request.body()) > 64000:
            raise HTTPException(413)
        try:
            raw = await request.json()
            try:
                old = load_settings(runtime.directory)
            except (ValueError, OSError):
                old = DesktopSettings()
            if not isinstance(raw, dict):
                raise ValueError
            # Mock gates are local-only deployment switches. The evaluation request
            # still has to opt in separately, so saving a gate never runs a mock job.
            allowed = {
                "database_url",
                "allowed_base_urls",
                "model_dir",
                "device",
                "precision",
                "load_in_4bit",
                "hardware_profile",
                "cuda_device_index",
                "max_input_tokens",
                "target_mock_enabled",
                "judge_mock_enabled",
                "path_b_mock_enabled",
            }
            if set(raw) - allowed:
                raise ValueError
            data = old.model_dump()
            if not raw.get("database_url"):
                raw.pop("database_url", None)  # blank password field means preserve
            data.update(raw)
            value = DesktopSettings.model_validate(data)
            # Reuse actual Path B validation including incompatible precision/quantization.
            from ai_judge.phase3.path_b_config import PathBSettings

            PathBSettings(
                _env_file=None, precision=value.precision, load_in_4bit=value.load_in_4bit
            )
            save_settings(runtime.directory, value)
        except (ValueError, ValidationError, OSError):
            return JSONResponse({"error": "desktop_settings_invalid"}, 422)
        runtime.restart_required = True
        return {"saved": True, "restart_required": True}

    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=assets / "assets"), name="assets")

    @app.get("/")
    async def index():
        if not (assets / "index.html").is_file():
            return HTMLResponse("前端建置資產缺失，請重新建置或重新安裝 AI Judge。", 503)
        text = (assets / "index.html").read_text()
        text = text.replace("</head>", '<meta name="ai-judge-desktop" content="1"></head>')
        return HTMLResponse(text)

    @app.get("/favicon.svg")
    async def favicon():
        return FileResponse(resource_root() / "packaging/assets/icon.svg")

    # HashRouter needs only /. Unknown API/assets/frontend paths remain real 404s.
    return DesktopSecurity(Dispatch(app, runtime), runtime)
