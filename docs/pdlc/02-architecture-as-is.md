# Этап 2. Архитектура «как есть»

Код прочитан на baseline `926f826eaef6179c092a936eede6c7363e425975`. Ссылки вида `путь:строка` относятся к этому коммиту. Здесь нет требований `BR-n` и нет предлагаемого решения.

## Запись этапа

| Поле | Значение |
|---|---|
| Роль | Агент описывает текущий путь Tether. Навыки Superpowers на этом этапе не вызываются. |
| Вход | Baseline SHA, код форка, `AGENTS.md`. |
| Выход | Этот файл и `docs/pdlc/constraints.yaml`. |
| Как используется дальше | Этап требований берёт отсюда факты и открытые вопросы. Дизайн и план обязаны соблюдать `C-n` из yaml. |

## Что делает эта часть системы

`FACT`. Ноутбук с Tether сам открывает websocket на сервер. Сервер не подключается к ноутбуку. После рукопожатия сервер шлёт клиенту кадры операций, а клиент шлёт кадры назад. Модуль так и назван: «Ephemeral reverse connections and streaming service transport», `backend/open_webui/utils/tether.py:1`.

`FACT`. Идентификатор устройства в списке машин пользователя выглядит как `tether:` плюс `connection_id`. Встроенный терминал: `backend/open_webui/utils/tether.py:571`. Терминал, который пользователь добавил на устройстве: `tether:{connection_id}:{service}`, `backend/open_webui/utils/tether.py:587`. Интерфейс помечает такие id как устройство: `src/lib/components/chat/MessageInput/MachineMenu.svelte:122`.

## Компоненты

### Приём подключения

| | |
|---|---|
| Ответственность | Принять websocket, проверить hello, привязать его к сессии пользователя, держать presence. |
| Файл | `backend/open_webui/routers/tether.py` |
| Как подключён | `app.include_router(..., prefix='/api/v1/tether')`, `backend/open_webui/main.py:840`. Сокет: `@router.websocket('/connect')`, `backend/open_webui/routers/tether.py:34`. Полный путь: `/api/v1/tether/connect`. |
| Зависимости | `AuthSessions`, разбор токена, `hub` из `backend/open_webui/utils/tether.py`. |

`FACT`. Первое текстовое сообщение должно быть JSON с `type == hello` и `version` только `1` или `2`. Иначе соединение закрывается. `backend/open_webui/routers/tether.py:40-42`.

`FACT`. Из hello в presence попадают: внутренний id сокета, id воркера, id сессии, id пользователя, `connection_id`, имя, флаг уведомлений, окно, предел потоков, список сервисов, список соединений. `backend/open_webui/routers/tether.py:66-78`.

`FACT`. Версия протокола `1` без списка сервисов получает сервис `open_terminal`. Версия `2` без списка сервисов не получает этого значения по умолчанию. `backend/open_webui/routers/tether.py:48-49`.

`FACT`. Токен должен быть сессией человека (`typ == session`) с сохранённой строкой `AuthSessions`, у которой есть `refresh_token_id`. `backend/open_webui/routers/tether.py:52-59`.

`FACT`. Поле песочницы обработчик не читает и в presence не пишет. `backend/open_webui/routers/tether.py:40-78`. Это ограничение `C-3`.

`FACT`. Пока сокет жив, клиент может прислать `type: services` и заменить имя, сервисы и соединения, либо `type: auth` и сменить токен той же сессии. Сменить пользователя нельзя. `backend/open_webui/routers/tether.py:129-169`.

### Hub, presence и Redis

| | |
|---|---|
| Ответственность | Память сокетов этого процесса, запись presence, доставка кадра на тот воркер, который держит сокет. |
| Файл | `backend/open_webui/utils/tether.py`, класс `Hub` с `backend/open_webui/utils/tether.py:317`, экземпляр `hub` на `backend/open_webui/utils/tether.py:510`. |
| Интерфейс | `start`, `presence`, `presences`, `open`, `send`, `returned`. |

`FACT`. Ключ presence: `{REDIS_KEY_PREFIX}:tether:presence:{user}:{connection_id}`, TTL 60 секунд. `backend/open_webui/utils/tether.py:329-330` и запись `backend/open_webui/routers/tether.py:92`. Канал воркера: `{REDIS_KEY_PREFIX}:tether:worker:{worker}`, `backend/open_webui/utils/tether.py:326-327`.

`FACT`. `UVICORN_WORKERS` читается из окружения, по умолчанию 1. `backend/open_webui/env.py:447-450`. `REDIS_URL` по умолчанию пустая строка. `backend/open_webui/env.py:369`.

`FACT`. Если нет `REDIS_URL` и нет sentinel-хостов, при `UVICORN_WORKERS > 1` метод `Hub.start` бросает HTTP 503 с текстом `Tether requires Redis with multiple WebUI workers.` При одном воркере Redis не поднимается, presence остаётся в памяти процесса. `backend/open_webui/utils/tether.py:340-343`. Это ограничение `C-1`.

`FACT`. Флаг для страницы логина считается отдельно: tether включён, когда включены websocket и либо один воркер, либо непустой `REDIS_URL`. `backend/open_webui/main.py:2520`. Sentinel в этой строке не упоминается. `OPEN QUESTION`: расходится ли флаг интерфейса с правилом `Hub.start`, когда заданы только sentinel-хосты. На дизайн политик это не влияет, пока не выбран способ хранить их между воркерами.

`FACT`. Кадр к устройству на другом воркере уходит в Redis publish. `backend/open_webui/utils/tether.py:488-493`.

### Релей к устройству

| | |
|---|---|
| Ответственность | Открыть поток к сервису устройства и передать HTTP, websocket или, для MCP, stdio. |
| Файл | `RelayClient`, `backend/open_webui/utils/tether.py:729`. Открытие потока: `Hub.open`, `backend/open_webui/utils/tether.py:446`. |
| Зависимости | presence, живая сессия, имя сервиса из presence. |

`FACT`. `Hub.open` отказывает, если presence нет, сессия больше не действует, сервиса нет в списке или потоков уже слишком много. `backend/open_webui/utils/tether.py:446-458`.

`FACT`. `RelayClient` принимает только URL со схемой `tether`. Для HTTP он шлёт кадр `http-open` с методом, путём, query и заголовками. Для websocket шлёт `ws-open`. `backend/open_webui/utils/tether.py:780-815`. Тело запроса уходит отдельными кадрами следом. Команду ноутбука исполняет клиент, не этот процесс. Это ограничение `C-2`.

`FACT`. Для сервиса `open_terminal` клиент релея добавляет заголовок `X-User-Id`. Для остальных сервисов пользователя этот заголовок не ставится. `backend/open_webui/utils/tether.py:786-788`.

`FACT`. Соединения, которые пользователь добавил в Tether, приходят в hello как список. У элемента есть `type` из `openai`, `openapi`, `terminal`, `mcp`, имя и имя сервиса. У MCP ещё `transport` (`stdio` или `streamable-http`) и `revision`. Адреса и ключи в этом списке не передаются. `backend/open_webui/utils/tether.py:71-97` и комментарий на `backend/open_webui/utils/tether.py:72-73`. То же для моделей: «Tether adds the key; the URL and key never reach this server.» `backend/open_webui/routers/openai.py:1512-1514`.

### Прокси терминала

| | |
|---|---|
| Ответственность | Пустить браузер и агента к Open Terminal выбранной машины: HTTP и websocket. |
| Файл | `backend/open_webui/routers/machines.py` |
| Префикс | `/api/v1/machines`, `backend/open_webui/main.py:870`. |
| Выбор транспорта | `get_machine_client`, `backend/open_webui/utils/machines/__init__.py:100-115`. Для URL `tether://` возвращается `RelayClient`. Для `ssh://` и `local://` возвращается другой клиент. Иной URL идёт обычным HTTP. |

`FACT`. HTTP-прокси `/{server_id}/{path}` вызывает `get_machine_client` и передаёт метод, URL и тело дальше. `backend/open_webui/routers/machines.py:561-580` и `backend/open_webui/routers/machines.py:676-696`. Пути `api/v1/policies`, `api/v1/status` и `api/v1/terminals` этот прокси наружу не отдаёт. `backend/open_webui/routers/machines.py:55` и проверка `backend/open_webui/routers/machines.py:605-609`.

`FACT`. В теле прокси есть ветка для пути `proxy/<порт>/`. Сервер видит номер порта в пути и переписывает `Location`, если ответ указывает на `http://localhost:<тот же порт>`. `backend/open_webui/routers/machines.py:708-722`. Что ноутбук делает с остальным сетевым трафиком, этот файл не описывает.

`FACT`. Websocket-прокси есть для `events`, `execute`, статуса процесса, сессии терминала, потока рабочего стола и звука. `backend/open_webui/routers/machines.py:851-880`. После открытия кадры текста и байтов копируются в обе стороны без разбора содержимого. `backend/open_webui/routers/machines.py:961-983`. Открытие сессии терминала пишется событием `TERMINAL_SESSION_OPENED`. `backend/open_webui/routers/machines.py:950-958`. Отдельного события на каждый введённый кадр нет.

`FACT`. Машина ищется в `find_machine_connection`. Для id без префикса `template:` список берётся из `get_machine_connections` того пользователя, чья сессия исполняется. `backend/open_webui/utils/machines/__init__.py:453-460`. Записи Tether в этом списке получают `access_grants` только на этого пользователя. `backend/open_webui/utils/tether.py:577-580` и `backend/open_webui/utils/tether.py:594-597`.

`FACT`. `has_machine_write_access` для id без префикса `template:` сразу возвращает ложь. `backend/open_webui/utils/machines/__init__.py:199-202`. Устройство Tether этим путём не администрируется как шаблон машины.

`FACT`. Прокси и поиск машины не работают, если выключены tool servers. `backend/open_webui/utils/machines/__init__.py:375-376`. Флаг: `ENABLE_TOOL_SERVERS`, `backend/open_webui/env.py:1187`. Приём сокета `/api/v1/tether/connect` этот флаг не проверяет: в `backend/open_webui/routers/tether.py` такого чтения нет.

### Инструменты и модели на устройстве

| Вызов | Куда идёт | Единая точка с терминальным прокси |
|---|---|---|
| OpenAPI-инструмент, который пользователь добавил в Tether | `execute_tool_server` берёт `get_machine_client`. `backend/open_webui/utils/tools.py:2045-2056`. Список серверов: `backend/open_webui/utils/tools.py:1798-1811`. | Да, если URL схемы `tether`. |
| MCP на устройстве | `connect_mcp_server` для id с префиксом `tether:` собирает блок `tether` и не кладёт в конфиг фильтр имён. `backend/open_webui/utils/tools.py:221-237`. Дальше `MCPClient` вызывает `tether_transport`. `backend/open_webui/utils/mcp/client.py:156-159`. | Нет. Stdio идёт через `hub.open` и кадр `stdio-open`. `backend/open_webui/utils/mcp/tether.py:130-152`. |
| Модель OpenAI, добавленная на устройстве | `RelayClient` создаётся прямо в роутере. `backend/open_webui/routers/openai.py:262-268` и `backend/open_webui/routers/openai.py:1511-1514`. | Нет, `get_machine_client` не вызывается. |
| Уведомление на рабочий стол | `hub.send` с типом `notification`. `backend/open_webui/utils/tether.py:513-555`. | Нет. |

`FACT`. Фильтр имён MCP `function_name_filter_list` применяется ко всем MCP-подключениям, у которых это поле есть в конфиге. `backend/open_webui/utils/tools.py:282-293`. У подключения, собранного для Tether, в конфиге только `enable` и `access_grants`. `backend/open_webui/utils/tools.py:228-231`. Значит для такого подключения список имён пуст и отбора нет.

`FACT`. Комментарий транспорта MCP: «Commands, endpoints and credentials stay on the device.» `backend/open_webui/utils/mcp/tether.py:1`.

### Настройки, роли и группы

| | |
|---|---|
| Настройки сервера | Таблица ключ-значение, значение JSON. `backend/open_webui/models/config.py:1-8`. Список машин администратора читается ключом `machines.connections`. `backend/open_webui/utils/tether.py:561`. |
| Пользователь | Колонка `role`, значение по умолчанию `pending`. `backend/open_webui/models/users.py:161`. |
| Доступ к соединению | `has_connection_access`. Админ с обходом доступа проходит всегда. Пустой список грантов оставляет соединение только админу. Иначе читаются гранты пользователя и его групп. `backend/open_webui/utils/access_control/__init__.py:146-174`. |
| Группа | Таблица `group`, колонка `permissions` типа JSON. `backend/open_webui/models/groups.py:36-52`. |

`FACT`. Запись устройства Tether в список машин не читается из `Config` и не пишется в `group.permissions`. Она собирается из presence на время подключения. В `backend/open_webui/utils/tether.py` слова policy, sandbox и group не встречаются; единственные `permission` там стоят внутри `access_grants` на одного пользователя.

`FACT`. Уведомление на устройство не уходит пользователю с ролью `pending` и не уходит, если у пользователя выключены уведомления в настройках. `backend/open_webui/utils/tether.py:523-528`. На команды терминала эта проверка не распространяется: она внутри `notify`.

## Есть ли одна точка для вызовов `tether:*`

`FACT`. Одной функции, через которую проходят все такие вызовы, нет.

Общий низ для кадров, которые сервер всё же отправляет на устройство, это `Hub.open` и `Hub.send`. До них вызовы приходят тремя путями:

1. HTTP и websocket терминала и OpenAPI-инструмента: `get_machine_client` → `RelayClient`.
2. Модели на устройстве: `RelayClient` напрямую, без `get_machine_client`.
3. MCP stdio: `hub.open` и кадр `stdio-open`, без `RelayClient._request`.

`FACT`. Даже на пути 1 содержимое разное. HTTP-прокси передаёт тело запроса как поток. Websocket терминала копирует текст и байты без разбора. Сервер эти байты видит, потому что они идут через него. Сейчас он не выделяет из них команду оболочки и не сверяет её со списком.

`OPEN QUESTION`. Какие из этих путей входят в будущую политику: HTTP к терминалу, кадры websocket терминала, MCP, вызовы модели на устройстве, уведомления. Код сам границу не задаёт.

## Ограничения, записанные в yaml

Файл `docs/pdlc/constraints.yaml`.

| ID | Смысл | Откуда |
|---|---|---|
| C-1 | Несколько воркеров без Redis или sentinel не держат Tether. | `backend/open_webui/utils/tether.py:340-342` |
| C-2 | Сервер ретранслирует кадры и не исполняет команду на ноутбуке. Клиент Tether эта работа не меняет. | `backend/open_webui/utils/tether.py:807-815` |
| C-3 | Hello не сообщает песочницу, presence её не хранит. | `backend/open_webui/routers/tether.py:40-78` |

В yaml нет утверждений про лицензию Tether и про то, принимает ли репозиторий Tether pull request. Эти утверждения были в постановке, файлы репозитория Tether для них не открывались.

## Открытые вопросы

1. Что считать сетевым белым списком. Сервер видит путь вида `proxy/<порт>/` и тело запросов, которые сам ретранслирует. Трафик ноутбука, который не пришёл кадром релея, сервер не видит. `C-2`.
2. Как сервер узнает, что подключение в песочнице, если hello этого не сообщает. `C-3`.
3. Как узнавать команду так, чтобы обёртка вроде `sh -c` не обходила белый список. Сейчас команда из кадра не выделяется.
4. Какие пути вызова входят в политику. Список выше.
5. Какая версия приложения Tether нужна для приёмки. В этом коммите Open WebUI номер приложения не задан. Это уже записано в `docs/pdlc/00-baseline.md`.

## Decisions

| Кто | Что |
|---|---|
| Агент предложил | Три ограничения: Redis при нескольких воркерах, граница релея, отсутствие признака песочницы в hello. Лицензию Tether и запрет pull request в клиентский репозиторий не записывать, пока их текст не открыт. |
| Человек принял | Пока ничего. Этап останавливается на этом списке. |
| Человек изменил | Нет. |

## СТОП

Дальше, к бизнес-требованиям, переход только после ответа человека на список `C-1`, `C-2` и `C-3`.
