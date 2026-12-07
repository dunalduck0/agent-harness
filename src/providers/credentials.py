"""Groq credential retrieval and current-user DPAPI encryption."""

import importlib
import os
import stat
from pathlib import Path

from utils.errors import AgentError

SETUP_MESSAGE = r"Run .\setup.ps1 in an interactive PowerShell terminal."


def credential_path() -> Path:
    local = os.environ.get("LOCALAPPDATA")
    if not local:
        raise AgentError("ProviderUnavailable", SETUP_MESSAGE)
    return Path(local) / "Groq" / "api-key.txt"


def require_plain_path(path: Path) -> None:
    for part in reversed((path, *path.parents)):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise OSError("Credential path is a reparse point")


def protect(data: bytes) -> bytes:
    module = importlib.import_module("win32crypt")
    error_type = importlib.import_module("pywintypes").error
    try:
        result: object = module.CryptProtectData(data, None, None, None, None, 1)
    except error_type:
        raise OSError("DPAPI protection failed") from None
    if not isinstance(result, bytes):
        raise ValueError("Invalid DPAPI result")
    return result


def unprotect(data: bytes) -> bytes:
    module = importlib.import_module("win32crypt")
    error_type = importlib.import_module("pywintypes").error
    try:
        result: object = module.CryptUnprotectData(data, None, None, None, 1)
    except error_type:
        raise OSError("DPAPI unprotection failed") from None
    if (
        not isinstance(result, tuple)
        or len(result) != 2
        or not isinstance(result[1], bytes)
    ):
        raise ValueError("Invalid DPAPI result")
    return result[1]


def load_key() -> str:
    if "GROQ_API_KEY" in os.environ:
        key = os.environ["GROQ_API_KEY"]
        if key.strip():
            return key
        raise AgentError("ProviderUnavailable", SETUP_MESSAGE)
    try:
        path = credential_path()
        require_plain_path(path)
        encrypted = bytes.fromhex(path.read_text(encoding="ascii"))
        key = unprotect(encrypted).decode("utf-16-le")
        if not key.strip():
            raise ValueError("Empty key")
        return key
    except (OSError, ValueError, UnicodeError, ImportError):
        raise AgentError("ProviderUnavailable", SETUP_MESSAGE) from None
