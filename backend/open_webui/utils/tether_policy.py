"""Чистые решения политик Tether. Модуль ничего не отправляет.

BR-1, BR-2, BR-3, BR-4.
Constraints: C-2, C-3.
"""

from dataclasses import dataclass
from urllib.parse import urlparse


@dataclass(frozen=True)
class TetherPolicy:
    addresses: tuple[str, ...]
    mcp_services: tuple[str, ...]
    commands: tuple[str, ...]


@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    rule: str | None
    command: str | None
    detail: str | None


def decide_console(command: str | None, sandbox: bool, policy: TetherPolicy) -> PolicyDecision:
    text = command if isinstance(command, str) else None
    if not sandbox:
        return PolicyDecision(False, 'BR-3', text, None)
    if not text or not text.strip() or not _command_allowed(text, policy.commands):
        return PolicyDecision(False, 'BR-4', text, None)
    host = _forbidden_host(text, policy.addresses)
    if host is not None:
        return PolicyDecision(False, 'BR-1', text, host)
    return PolicyDecision(True, None, text, None)


def decide_mcp(service: str, policy: TetherPolicy) -> PolicyDecision:
    if service in policy.mcp_services:
        return PolicyDecision(True, None, None, None)
    return PolicyDecision(False, 'BR-2', None, service)


def _command_allowed(command: str, commands: tuple[str, ...]) -> bool:
    first = command.split(maxsplit=1)[0]
    last = first.rsplit('/', 1)[-1]
    return first in commands or last in commands


def _forbidden_host(command: str, addresses: tuple[str, ...]) -> str | None:
    allowed = {item.lower() for item in addresses}
    for piece in command.split():
        host = _host(piece)
        if host is not None and host not in allowed:
            return host
    return None


def _host(piece: str) -> str | None:
    token = piece.strip('\'"')
    if '://' not in token:
        return None
    hostname = urlparse(token).hostname
    if not hostname:
        return None
    return hostname.lower()
