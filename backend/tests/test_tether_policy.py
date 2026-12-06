import pytest
from open_webui.models.config import Config
from open_webui.utils.tether_policy import (
    PolicyDecision,
    TetherPolicy,
    console_door,
    decide_console,
    decide_mcp,
    decide_stream,
    denial_record,
    load_tether_policy,
)


def test_listed_host_and_command_pass_when_sandbox_is_known():
    policy = TetherPolicy(addresses=('ok.example',), mcp_services=(), commands=('curl',))
    decision = decide_console('curl https://ok.example', sandbox=True, policy=policy)
    assert decision.allowed is True
    assert decision.rule is None


def test_no_sandbox_denies_before_allowlists():
    policy = TetherPolicy(addresses=('evil.example',), mcp_services=(), commands=('curl',))
    decision = decide_console('curl https://evil.example', sandbox=False, policy=policy)
    assert decision.allowed is False
    assert decision.rule == 'BR-3'


def test_wrapper_does_not_hide_a_forbidden_host():
    policy = TetherPolicy(addresses=('ok.example',), mcp_services=(), commands=('sh',))
    decision = decide_console('sh -c "curl https://evil.example"', sandbox=True, policy=policy)
    assert decision.allowed is False
    assert decision.rule == 'BR-1'
    assert decision.command == 'sh -c "curl https://evil.example"'


def test_parent_host_does_not_allow_subdomain():
    policy = TetherPolicy(addresses=('evil.example',), mcp_services=(), commands=('curl',))
    decision = decide_console('curl https://a.evil.example', sandbox=True, policy=policy)
    assert decision.allowed is False
    assert decision.rule == 'BR-1'


def test_mcp_uses_service_token_only():
    policy = TetherPolicy(addresses=(), mcp_services=('github',), commands=())
    assert decide_mcp('github', policy).allowed is True
    assert decide_mcp('GitHub', policy).allowed is False
    assert decide_mcp('GitHub', policy).rule == 'BR-2'


@pytest.mark.asyncio
async def test_missing_config_is_an_empty_policy(monkeypatch):
    async def fake_get(key, default=None):
        return default

    monkeypatch.setattr(Config, 'get', fake_get)
    policy = await load_tether_policy()
    assert policy == TetherPolicy(addresses=(), mcp_services=(), commands=())


def test_status_get_is_not_a_console_door():
    policy = TetherPolicy(addresses=(), mcp_services=(), commands=())
    assert console_door('tether://device', 'GET', 'execute/abc/status', None, False, policy) is None


def test_post_execute_on_tether_is_closed_without_sandbox():
    policy = TetherPolicy(addresses=('ok.example',), mcp_services=(), commands=('curl',))
    decision = console_door('tether://device', 'POST', 'execute', 'curl https://ok.example', False, policy)
    assert decision is not None
    assert decision.allowed is False
    assert decision.rule == 'BR-3'


def test_plain_http_machine_is_not_a_door():
    policy = TetherPolicy(addresses=(), mcp_services=(), commands=())
    assert console_door('http://terminal.local', 'POST', 'execute', 'curl https://evil.example', False, policy) is None


def test_denial_record_keeps_the_full_command_and_does_not_allow_it():
    decision = PolicyDecision(False, 'BR-1', 'sh -c "curl https://evil.example"', 'evil.example')
    record = denial_record('user-1', 'connection-1', decision)
    assert record['command'] == 'sh -c "curl https://evil.example"'
    assert record['rule'] == 'BR-1'
    assert record['allowed'] is False


def test_url_flag_does_not_hide_a_forbidden_host():
    policy = TetherPolicy(addresses=('evil.example',), mcp_services=(), commands=('curl',))
    decision = decide_console('curl --url=https://a.evil.example', sandbox=True, policy=policy)
    assert decision.allowed is False
    assert decision.rule == 'BR-1'
    assert decision.detail == 'a.evil.example'


def test_sandbox_opens_a_console_stream_that_has_no_command_text():
    closed = decide_stream(False)
    assert closed.allowed is False
    assert closed.rule == 'BR-3'
    opened = decide_stream(True)
    assert opened.allowed is True
    assert opened.rule is None
