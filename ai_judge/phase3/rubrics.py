"""Local Path A rubric catalog; judge configurations retain immutable policy snapshots."""

import json
import os
import re
import stat
import tempfile
from collections.abc import Iterable
from hashlib import sha256
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, field_validator

from ai_judge.phase1.importers import strict_json
from ai_judge.phase3.default_rubric import DEFAULT_RUBRIC_INSTRUCTIONS, DEFAULT_RUBRIC_VERSION

VERSION_PATTERN = r"^\w[\w.-]{0,199}$"
MAX_FILE_CHARACTERS = 400000


class RubricError(Exception):
    def __init__(self, code: str, status: int = 422):
        super().__init__(code)
        self.code, self.status = code, status


class RubricWrite(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    version: str = Field(pattern=VERSION_PATTERN, max_length=200)
    instructions: str = Field(min_length=1, max_length=64000)

    @field_validator("version")
    @classmethod
    def safe_windows_filename(cls, value: str) -> str:
        stem = value.split(".", 1)[0].upper()
        if stem in {"CON", "PRN", "AUX", "NUL"} or (
            len(stem) == 4 and stem[:3] in {"COM", "LPT"} and stem[3] in "123456789"
        ):
            raise ValueError("Reserved rubric version name")
        return value

    @field_validator("instructions")
    @classmethod
    def non_blank_instructions(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Rubric instructions cannot be blank")
        return value


class RubricUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    instructions: str = Field(min_length=1, max_length=64000)

    @field_validator("instructions")
    @classmethod
    def non_blank_instructions(cls, value: str) -> str:
        return RubricWrite.non_blank_instructions(value)


class RubricView(RubricWrite):
    is_default: bool


class RubricStore:
    def __init__(self, directory: Path = Path("config/local/judges/rubrics")):
        self.directory = directory

    def _path(self, version: str) -> Path:
        if not re.fullmatch(VERSION_PATTERN, version):
            raise RubricError("invalid_rubric_version")
        return self.directory / f"{version}.json"

    def _deleted_marker(self, version: str) -> Path:
        self._path(version)
        return self.directory / f".deleted-{sha256(version.encode()).hexdigest()}"

    def _read(self, version: str) -> RubricView:
        path = self._path(version)
        try:
            if path.is_symlink():
                raise RubricError("rubric_permissions_invalid", 503)
            descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
            with os.fdopen(descriptor, "r", encoding="utf-8") as stream:
                info = os.fstat(stream.fileno())
                if not stat.S_ISREG(info.st_mode) or (os.name != "nt" and info.st_mode & 0o077):
                    raise RubricError("rubric_permissions_invalid", 503)
                raw = stream.read(MAX_FILE_CHARACTERS + 1)
                if len(raw) > MAX_FILE_CHARACTERS:
                    raise RubricError("invalid_saved_rubric", 503)
            value = RubricWrite.model_validate(strict_json(raw))
            if value.version != version:
                raise RubricError("invalid_saved_rubric", 503)
            return RubricView(**value.model_dump(), is_default=version == DEFAULT_RUBRIC_VERSION)
        except FileNotFoundError:
            raise RubricError("rubric_not_found", 404) from None
        except (OSError, UnicodeError):
            raise RubricError("rubric_storage_unavailable", 503) from None
        except (ValueError, TypeError, RecursionError):
            raise RubricError("invalid_saved_rubric", 503) from None

    def get(self, version: str) -> RubricView:
        if version == DEFAULT_RUBRIC_VERSION and not os.path.lexists(self._path(version)):
            return RubricView(
                version=version, instructions=DEFAULT_RUBRIC_INSTRUCTIONS, is_default=True
            )
        return self._read(version)

    def list(self) -> list[RubricView]:
        values = [self.get(DEFAULT_RUBRIC_VERSION)]
        if self.directory.is_dir():
            for path in sorted(self.directory.glob("*.json")):
                if path.stem == DEFAULT_RUBRIC_VERSION:
                    continue
                try:
                    values.append(self._read(path.stem))
                except RubricError:
                    continue
        return values

    def import_existing(self, config_stores: Iterable[object]) -> None:
        """Copy compatible legacy policies once; never alter saved Judge configurations."""
        for store in config_stores:
            for item in store.list():
                policy = item["configuration"]["policy"]
                try:
                    value = RubricWrite(
                        version=policy["judge_version"], instructions=policy["instructions"]
                    )
                except (KeyError, TypeError, ValueError):
                    continue
                if value.version == DEFAULT_RUBRIC_VERSION:
                    continue
                if os.path.lexists(self._deleted_marker(value.version)):
                    continue
                try:
                    self.get(value.version)
                except RubricError as error:
                    if error.status != 404:
                        raise
                    try:
                        self.create(value)
                    except RubricError as conflict:
                        if conflict.status != 409:
                            raise

    def _write(self, value: RubricWrite, *, replace: bool) -> RubricView:
        value = RubricWrite.model_validate(value.model_dump())
        path = self._path(value.version)
        temporary = None
        try:
            self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            descriptor, temporary = tempfile.mkstemp(prefix=".rubric-", dir=self.directory)
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                if hasattr(os, "fchmod"):
                    os.fchmod(stream.fileno(), 0o600)
                json.dump(value.model_dump(), stream, ensure_ascii=False, allow_nan=False)
                stream.flush()
                os.fsync(stream.fileno())
            if replace:
                os.replace(temporary, path)
                temporary = None
            else:
                os.link(temporary, path)
            return RubricView(
                **value.model_dump(), is_default=value.version == DEFAULT_RUBRIC_VERSION
            )
        except FileExistsError:
            raise RubricError("rubric_version_exists", 409) from None
        except OSError:
            raise RubricError("rubric_storage_unavailable", 503) from None
        finally:
            if temporary is not None:
                try:
                    os.unlink(temporary)
                except OSError:
                    pass

    def create(self, value: RubricWrite) -> RubricView:
        if value.version == DEFAULT_RUBRIC_VERSION:
            raise RubricError("rubric_version_exists", 409)
        return self._write(value, replace=False)

    def update(self, version: str, value: RubricUpdate) -> RubricView:
        self.get(version)
        return self._write(
            RubricWrite(version=version, instructions=value.instructions), replace=True
        )

    def delete(self, version: str) -> None:
        if version == DEFAULT_RUBRIC_VERSION:
            raise RubricError("default_rubric_cannot_be_deleted", 409)
        path = self._path(version)
        try:
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode) or (os.name != "nt" and info.st_mode & 0o077):
                raise RubricError("rubric_permissions_invalid", 503)
            marker = self._deleted_marker(version)
            try:
                descriptor = os.open(marker, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                os.close(descriptor)
            except FileExistsError:
                pass
            path.unlink()
        except FileNotFoundError:
            raise RubricError("rubric_not_found", 404) from None
        except OSError:
            raise RubricError("rubric_storage_unavailable", 503) from None
