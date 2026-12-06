"""Чистые решения политик Tether. Модуль ничего не отправляет.

BR-1, BR-2, BR-3, BR-4.
Constraints: C-1, C-2, C-3.
"""

import logging
from dataclasses import dataclass
from urllib.parse import urlparse

from open_webui.models.config import Config

log = logging.getLogger(__name__)

ADDRESS_ALLOWLIST_KEY = 'tether.address_allowlist'
MCP_ALLOWLIST_KEY = 'tether.mcp_allowlist'
COMMAND_ALLOWLIST_KEY = 'tether.command_allowlist'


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


def decide_stream(sandbox: bool) -> PolicyDecision:
    # BR-3. У websocket и агента нет строки command. Constraints: C-2, C-3.
    if not sandbox:
        return PolicyDecision(False, 'BR-3', None, None)
    return PolicyDecision(True, None, None, None)


def _allowlist(value: object) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    return tuple(item for item in value if isinstance(item, str))


async def load_tether_policy() -> TetherPolicy:
    # C-1: каждый вызов читает Config. Списки не кэшируются в модуле.
    return TetherPolicy(
        addresses=_allowlist(await Config.get(ADDRESS_ALLOWLIST_KEY)),
        mcp_services=_allowlist(await Config.get(MCP_ALLOWLIST_KEY)),
        commands=_allowlist(await Config.get(COMMAND_ALLOWLIST_KEY)),
    )


def refusal_text(decision: PolicyDecision) -> str:
    rule = decision.rule or 'BR'
    return f'Сервер не отправил действие через Tether ({rule})'


def explicit_sandbox(presence: object) -> bool:
    # C-3: hello это поле не пишет. Истина только если признак уже лежит в presence.
    return isinstance(presence, dict) and presence.get('sandbox') is True


async def sandbox_for_url(user_id: str, url: str) -> bool:
    from open_webui.utils.tether import hub

    connection_id = urlparse(url).hostname
    if not user_id or not connection_id:
        return False
    return explicit_sandbox(await hub.presence(user_id, connection_id))


def console_door(
    url: str,
    method: str,
    path: str,
    command: str | None,
    sandbox: bool,
    policy: TetherPolicy,
) -> PolicyDecision | None:
    # BR-1, BR-3, BR-4. Constraints: C-2, C-3. None — это не консольная дверь Tether.
    if urlparse(url).scheme != 'tether':
        return None
    normalized = path.lstrip('/')
    verb = method.upper()
    if verb == 'GET' and (normalized == 'execute' or normalized.startswith('execute/')):
        return None
    if verb == 'POST' and normalized.rstrip('/') == 'execute':
        return decide_console(command, sandbox, policy)
    return None


def denial_record(user_id: str, connection_id: str, decision: PolicyDecision) -> dict:
    # BR-1, BR-2, BR-3, BR-4. Constraints: C-2. Журнал не меняет отказ и ничего не отправляет.
    record = {
        'user_id': user_id,
        'connection_id': connection_id,
        'rule': decision.rule,
        'command': decision.command,
        'detail': decision.detail,
        'allowed': False,
    }
    log.info('tether_policy_denied %s', record)
    return record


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
        for host in _hosts(piece):
            if host not in allowed:
                return host
    return None


def _hosts(piece: str) -> tuple[str, ...]:
    token = piece.strip('\'"')
    found: list[str] = []
    search = 0
    while True:
        marker = token.find('://', search)
        if marker < 0:
            break
        start = marker
        while start > 0 and (token[start - 1].isalnum() or token[start - 1] in '+-.'):
            start -= 1
        if start < marker:
            hostname = urlparse(token[start:]).hostname
            if hostname:
                found.append(hostname.lower())
        search = marker + 3
    return tuple(found)
