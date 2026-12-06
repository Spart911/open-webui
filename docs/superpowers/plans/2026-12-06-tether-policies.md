# Tether Policy Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Сервер не пускает на ноутбук через Tether запрещённый адрес, чужой MCP и консольную команду.

**Architecture:** Чистые решения живут в одном модуле. Списки читаются из `Config`. Прокси терминала, старт встроенного агента и `Target.check` вызывают эти решения до отправки кадра. Сырые кадры в `Hub.send` не разбираются.

**Tech Stack:** Python, FastAPI, существующий `Config`, pytest.

**Spec:** `docs/superpowers/specs/2026-12-06-tether-policies-design.md`

Требования: `docs/requirements/2026-12-06-tether-policies-requirements.md` (`BR-1`, `BR-2`, `BR-3`, `BR-4`). Решения: `docs/adr/0001-tether-policy-enforcement.md` (`D-1`–`D-5`).

## Global Constraints

- `C-1`. При нескольких воркерах списки не живут в памяти процесса. Их читает `Config`. Новый Redis для политик не заводится.
- `C-2`. Отказ не отправляет кадр и не меняет клиент Tether. Текст отказа не обещает контроль над сетью мимо сервера.
- `C-3`. Признак песочницы из hello не появляется. Пока вызывающий код не передал `sandbox=True`, консоль закрыта.
- Пустой список и отсутствующий ключ ничего не разрешают.
- Список MCP сравнивается с полем `service`, не с `name`.
- `sh -c` не разбирается. Первое слово такой строки — `sh`.
- В журнал отказа по команде пишется полная строка команды.
- `ssh://`, `local://` и обычный HTTP этой политикой не затрагиваются.
- `GET` статуса `execute` консолью не считается.

## Review Focus

- Нет признака песочницы, но команда и хост в списках — отказ `BR-3`, кадр не уходит. Тест в задаче 1.
- `sh` разрешён, хост внутри `sh -c "..."` не разрешён — отказ `BR-1`, обёртка не становится отдельной командой. Тест в задаче 1.
- `evil.example` в списке не разрешает `a.evil.example`. Тест в задаче 1.
- Подпись MCP не совпадает с `service` и не разрешает вызов. Тест в задаче 1.
- Отказ пишется с полной командой и всё равно не разрешает отправку. Тест в задаче 4.

---

### Task 1: Чистые решения

**BR:** `BR-1`, `BR-3`, `BR-4`, и правило `BR-2` для одного `service`.

**Constraints:** `C-3`. Признак песочницы функция не выдумывает: без `sandbox=True` консоль получает `BR-3`. `C-2`. Результат `allowed=False` значит «кадр не отправлять»; функция сама ничего не отправляет.

**Files:**
- Create: `backend/open_webui/utils/tether_policy.py`
- Test: `backend/tests/test_tether_policy.py`

**Interfaces:**
- Consumes: нет
- Produces:
  - `TetherPolicy(addresses: tuple[str, ...], mcp_services: tuple[str, ...], commands: tuple[str, ...])`
  - `PolicyDecision(allowed: bool, rule: str | None, command: str | None, detail: str | None)`
  - `decide_console(command: str | None, sandbox: bool, policy: TetherPolicy) -> PolicyDecision`
  - `decide_mcp(service: str, policy: TetherPolicy) -> PolicyDecision`

- [ ] **Step 1: Write the failing test**

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest backend/tests/test_tether_policy.py -v`

Expected: FAIL, модуля `tether_policy` нет. Каталог запуска — корень репозитория. В этом коммите своего каталога pytest ещё нет: `pyproject.toml` не задаёт `testpaths`.

- [ ] **Step 3: Implement the signatures in `backend/open_webui/utils/tether_policy.py`**

Порядок `decide_console`: при `sandbox` ложном сразу `BR-3`. Иначе первое слово — кусок до пробела; у пути сравнивается и весь кусок, и последний сегмент после `/`. Регистр слова значим. Хост из текста берётся без DNS: у куска со `://` хост из URL, сравнение в нижнем регистре, точное. Поддомен отдельно. `decide_mcp` сравнивает строку `service` с `mcp_services` как есть.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest backend/tests/test_tether_policy.py -v`

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/open_webui/utils/tether_policy.py backend/tests/test_tether_policy.py
git commit -m "Add tether policy decisions for console, hosts, and MCP services."
```

### Task 2: Списки в Config

**BR:** `BR-1`, `BR-2`, `BR-4`.

**Constraints:** `C-1`. `load_tether_policy` читает три ключа через `Config.get` и не хранит их в переменной модуля. Второй воркер видит ту же базу. Новый ключ Redis не создаётся.

**Files:**
- Modify: `backend/open_webui/utils/tether_policy.py`
- Modify: `backend/open_webui/routers/configs.py` рядом с `get_machines_config`, `backend/open_webui/routers/configs.py:349`
- Test: `backend/tests/test_tether_policy.py`

**Interfaces:**
- Consumes: `TetherPolicy` из задачи 1
- Produces:
  - `async load_tether_policy() -> TetherPolicy`
  - `GET /api/v1/configs/tether` и `POST /api/v1/configs/tether`, только `get_admin_user`
  - тело: `addresses`, `mcp_services`, `commands`, каждый список строк

- [ ] **Step 1: Write the failing test**

```python
@pytest.mark.asyncio
async def test_missing_config_is_an_empty_policy(monkeypatch):
    async def fake_get(key, default=None):
        return default

    monkeypatch.setattr(Config, 'get', fake_get)
    policy = await load_tether_policy()
    assert policy == TetherPolicy(addresses=(), mcp_services=(), commands=())
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest backend/tests/test_tether_policy.py::test_missing_config_is_an_empty_policy -v`

Expected: FAIL, `load_tether_policy` не определена

- [ ] **Step 3: Implement `load_tether_policy` and the admin routes**

Ключи: `tether.address_allowlist`, `tether.mcp_allowlist`, `tether.command_allowlist`. Не список и не строка в значении отбрасываются, ключ становится пустым кортежем. `POST` пишет ровно эти три ключа через `Config.upsert` и доступен только администратору.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest backend/tests/test_tether_policy.py::test_missing_config_is_an_empty_policy -v`

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/open_webui/utils/tether_policy.py backend/open_webui/routers/configs.py backend/tests/test_tether_policy.py
git commit -m "Store tether allowlists in shared config."
```

### Task 3: Двери до отправки кадра

**BR:** `BR-1`, `BR-2`, `BR-3`, `BR-4`.

**Constraints:** `C-2`. При `allowed=False` функция двери возвращает отказ и не вызывает клиент релея. `C-3`. В дверь передаётся `sandbox=True` только если presence уже содержит явный истинный признак. Hello его не добавляет. `C-1`. Дверь берёт списки из `load_tether_policy`, не из своего кэша.

**Files:**
- Modify: `backend/open_webui/utils/tether_policy.py`
- Modify: `backend/open_webui/routers/machines.py` у `POST` прокси и у websocket `execute` и сессии терминала
- Modify: `backend/open_webui/utils/agents/transport.py` у `MachineTransport.request` и `start`, когда URL начинается с `tether://` и путь начинается с `/agents/`
- Modify: `backend/open_webui/utils/mcp/tether.py` в `Target.check` до `hub.open`
- Test: `backend/tests/test_tether_policy.py`

**Interfaces:**
- Consumes: `decide_console`, `decide_mcp`, `load_tether_policy`
- Produces:
  - `console_door(url: str, method: str, path: str, command: str | None, sandbox: bool, policy: TetherPolicy) -> PolicyDecision | None`
  - `None` значит «это не консольная дверь Tether, политику не применять»

- [ ] **Step 1: Write the failing test**

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest backend/tests/test_tether_policy.py::test_post_execute_on_tether_is_closed_without_sandbox -v`

Expected: FAIL, `console_door` не определена

- [ ] **Step 3: Implement `console_door` and call it before any relay send**

`console_door` смотрит только URL со схемой `tether`. `POST` с путём `execute` передаёт поле `command` в `decide_console`. `GET` под `execute/` возвращает `None`. Websocket сессии терминала и websocket `execute` вызывают `decide_console` с `command=None`: без песочницы это `BR-3`. `MachineTransport` на `/agents/` для `tether://` делает то же до `client.request` и до `ws_connect`. `Target.check` вызывает `decide_mcp` и бросает `RelayInterrupted` до `hub.open`, если решение не `allowed`.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest backend/tests/test_tether_policy.py -v`

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/open_webui/utils/tether_policy.py backend/open_webui/routers/machines.py backend/open_webui/utils/agents/transport.py backend/open_webui/utils/mcp/tether.py backend/tests/test_tether_policy.py
git commit -m "Refuse tether console and unlisted MCP services before relay."
```

### Task 4: Журнал отказа

**BR:** `BR-1`, `BR-3`, `BR-4`. Для `BR-2` в записи нет строки команды, есть `service` в `detail`.

**Constraints:** `C-2`. Запись в журнал не меняет `allowed` и не отправляет кадр.

**Files:**
- Modify: `backend/open_webui/utils/tether_policy.py`
- Test: `backend/tests/test_tether_policy.py`

**Interfaces:**
- Consumes: `PolicyDecision`
- Produces: `denial_record(user_id: str, connection_id: str, decision: PolicyDecision) -> dict`

- [ ] **Step 1: Write the failing test**

```python
def test_denial_record_keeps_the_full_command_and_does_not_allow_it():
    decision = PolicyDecision(False, 'BR-1', 'sh -c "curl https://evil.example"', 'evil.example')
    record = denial_record('user-1', 'connection-1', decision)
    assert record['command'] == 'sh -c "curl https://evil.example"'
    assert record['rule'] == 'BR-1'
    assert record['allowed'] is False
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest backend/tests/test_tether_policy.py::test_denial_record_keeps_the_full_command_and_does_not_allow_it -v`

Expected: FAIL, `denial_record` не определена

- [ ] **Step 3: Implement `denial_record` and call it only after a denial, before the error response**

Словарь содержит `user_id`, `connection_id`, `rule`, `command`, `detail`, `allowed=False`. Двери из задачи 3 вызывают её при отказе. Ответ клиенту по-прежнему 403 или закрытие websocket 4003, без фразы про контроль над всей сетью ноутбука.

- [ ] **Step 4: Run test to verify it passes**

Run: `python -m pytest backend/tests/test_tether_policy.py -v`

Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/open_webui/utils/tether_policy.py backend/tests/test_tether_policy.py
git commit -m "Log the full command when a tether policy denies it."
```

## Self-review

Покрытие: `BR-1` задачи 1 и 3, `BR-2` задачи 1 и 3, `BR-3` задачи 1 и 3, `BR-4` задача 1, журнал задача 4, `C-1` задача 2, `C-2` задачи 3 и 4, `C-3` задача 1. Прокси порта и OpenAPI вне bash в плане нет: дизайн вынес их из целей. Код продукта этим планом не написан и не запущен.

## Decisions

| Кто | Что |
|---|---|
| Агент предложил | Четыре задачи и проверки на чистых функциях, без подъёма всего сервера. |
| Человек принял | План 2026-12-06. Код по нему не начинать. |
| Человек изменил | 2026-12-06 отменил решение «код по плану не начинать» и явно попросил писать код. |
