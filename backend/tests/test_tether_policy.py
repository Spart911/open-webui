from open_webui.utils.tether_policy import TetherPolicy, decide_console, decide_mcp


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
