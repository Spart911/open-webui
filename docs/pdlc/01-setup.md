# Этап 1. Настройка фреймворка

## Запись этапа

| Поле | Значение |
|---|---|
| Роль | Агент ставит Superpowers и готовит правила команды. Навыки `brainstorming` и `writing-plans` на этом этапе только проверяются, ими фича не проектируется. |
| Вход | `docs/pdlc/00-baseline.md`, README Superpowers, документация Cursor установленной версии. |
| Выход | `AGENTS.md`, этот файл. Собственные навыки в репозиторий не записаны: текст ниже ждёт одобрения. |
| Как используется дальше | Проверка запуска принята по экспорту нового чата. Этап 2 читает код baseline и не вызывает эти навыки: они нужны на дизайне и плане. |

## Поддерживает ли Cursor этот фреймворк

`FACT`. README Superpowers на `main` содержит раздел Cursor. Установка по README: в чате агента команда `/add-plugin superpowers` либо поиск «superpowers» в marketplace плагинов. Страница marketplace: https://cursor.com/marketplace/superpowers. Манифест плагина версии 7.0.2: `.cursor-plugin/plugin.json`, поле `skills` = `./skills/`, поле `hooks` = `./hooks/hooks-cursor.json`.

`FACT`. Документация Cursor, сверенная для установленной версии 3.33.23:

- плагины ставятся из marketplace через Customize, либо для локальной проверки кладутся в `~/.cursor/plugins/local/<имя>` и подхватываются после перезагрузки окна: https://cursor.com/docs/plugins.md, раздел Test plugins locally;
- симлинк из `~/.cursor/plugins/local` на репозиторий вне этой папки Cursor пропускает;
- проектные навыки живут в `.cursor/skills/<имя>/SKILL.md` или `.agents/skills/<имя>/SKILL.md`: https://cursor.com/docs/skills.md;
- `AGENTS.md` в корне репозитория — поддерживаемый файл инструкций: https://cursor.com/docs/rules.md, раздел AGENTS.md.

`FACT`. Имена навыков в установленном дереве v7.0.2 совпадают с заданием: каталоги `skills/brainstorming` и `skills/writing-plans`, в frontmatter тех же файлов `name: brainstorming` и `name: writing-plans`.

## Что поставлено

`FACT`. Команду `/add-plugin` агент отправить не может: это команда поля ввода чата, отдельного инструмента для неё нет.

`FACT`. Вместо неё плагин скопирован клоном тега в каталог, который документация Cursor описывает для локальных плагинов:

| Поле | Значение |
|---|---|
| Путь | `~/.cursor/plugins/local/superpowers` |
| Тег | `v7.0.2` |
| SHA | `22f0b463e7a5e579904dd6211a520321035526f7` |
| Версия в манифесте | `7.0.2` |

В форк Open WebUI дерево Superpowers не копировалось.

`FACT`. Хук `hooks/hooks-cursor.json` на событие `sessionStart` вызывает `./hooks/run-hook.cmd session-start`. Ручной запуск из каталога плагина с переменной `CURSOR_PLUGIN_ROOT` завершился кодом 0 и вернул JSON с ключом `additional_context` (3536 байт). В тексте есть содержимое навыка `using-superpowers` и слово `brainstorming`. Это запуск скрипта человеком-агентом, не событие старта сессии Cursor.

`FACT`. Файл `skills/using-superpowers/SKILL.md` в разделе Platform Adaptation перечисляет Claude Code, Codex, Pi, Antigravity, Hermes Agent и Muse. Отдельной ссылки на Cursor там нет. Подключение Cursor описано хуком и marketplace, а не этим разделом.

## Проверка brainstorming и writing-plans

Тестовая фраза: «Тест фреймворка: однострочная заметка hello, без кода.»

`FACT`. В списке навыков, который эта сессия получила при старте, нет `brainstorming` и `writing-plans`. Сессия началась до копирования плагина. Инструмента с именем Skill в сессии нет. Блока `additional_context` от хука Superpowers в начале сессии не было.

`FACT`. Оба `SKILL.md` открыты с диска установленной копии.

- `skills/brainstorming/SKILL.md:21-23` относит короткую однозначную просьбу к быстрому действию, а не к дизайн-документу.
- `skills/writing-plans/SKILL.md:12` требует в начале объявить: «I'm using the writing-plans skill to create the implementation plan.» Файл плана по умолчанию: `docs/superpowers/plans/YYYY-MM-DD-<feature-name>.md` (`writing-plans/SKILL.md:16-17`).

Этот прогон не засчитан как запуск фреймворка. Агент прочитал файлы и не стал писать тестовый план в `docs/superpowers/plans/`, чтобы ручное следование тексту не выглядело как сработавший навык.

### Перезагрузка окна, 2026-12-06 11:51

`FACT`. Человек перезагрузил окно и спросил, помогло ли это. Лог `Cursor Plugins.log` окна, открытого в 11:51, содержит строку `loadUserLocalPlugin superpowers loaded` и итог `Plugins reload completed: 2 plugins loaded (0 extension, 0 retained), 0 failures`. Второй плагин в том же логе — marketplace-плагин miro. Ошибок загрузки superpowers в этом фрагменте нет.

`FACT`. В том же окне лог хуков проекта (`cursor.hooks...log`) не содержит запуска `session-start` плагина Superpowers. Файл `pdlc/.cursor/hooks.json` отсутствует. Сообщение лога `Failed to parse project hooks configuration` относится к проектным хукам, не к хуку плагина.

`FACT`. После перезагрузки этот же чат продолжается. В списке навыков, который агент видит в чате, по-прежнему нет `brainstorming` и `writing-plans`. Плагин miro в списке есть: он был установлен до начала чата. Запуск навыков в этом чате не подтверждён.

### Новый чат, экспорт 2026-12-06 11:58:43

`FACT`. Человек принёс экспорт чата Grok Build 3.33.23. В ответе того чата написано, что `brainstorming` и `writing-plans` есть в его списке навыков и пришли из плагина Superpowers. В том же ответе есть дословное объявление `I'm using the writing-plans skill to create the implementation plan.` и заголовок плана с полями, которые задаёт `writing-plans`: Goal, Architecture, Tech Stack, Spec, Global Constraints, Review Focus, задача со шагами-чекбоксами. Тот чат пишет «файлов нет» и «проверка запуска: да».

`FACT`. Это отчёт другого чата, не повторный просмотр списка навыков в чате, где писался baseline. Каталог навыков этого чата по-прежнему собран до установки плагина.

Проверка для этапа 1 принята: свежий чат после перезагрузки запустил оба навыка по их тексту. Этапы 4 и 6 в этом чате идут чтением тех же `SKILL.md` установленной копии, потому что здесь имена в каталог сессии не попали.

## Что поставляет фреймворк

`FACT` по README v7.0.2 и списку `skills/` установленной копии. Фреймворк поставляет навыки и стартовый хук, не код Open WebUI.

Навыки, которые задание использует по имени: `brainstorming`, `writing-plans`.

Остальные навыки той же поставки: `using-superpowers`, `using-git-worktrees`, `writing-skills`, `executing-plans`, `subagent-driven-development`, `test-driven-development`, `systematic-debugging`, `verification-before-completion`, `requesting-code-review`, `receiving-code-review`, `dispatching-parallel-agents`, `finishing-a-development-branch`, `diagnosing-superpowers`.

`FACT`. Путь плана в установленной копии: `docs/superpowers/plans/YYYY-MM-DD-<feature-name>.md` (`skills/writing-plans/SKILL.md:16-17`). Путь дизайна: `docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md` (`skills/brainstorming/SKILL.md:245-246`). Оба совпадают с путями из задания. Предпочтение человека эти пути отменяет: в проверке план попросили оставить в чате, и новый чат так и сделал.

## Что добавила команда

`FACT`. В корне форка создан `AGENTS.md`. Он содержит правила качества из задания и обязательную фразу про `business-requirements`, `BR-ID` и `Constraints: C-n`. Файл ссылается на `docs/pdlc/constraints.yaml`. Самого yaml ещё нет: его пишет этап 2 из подтверждённых ограничений.

`FACT`. Собственные навыки не созданы. Задание просит не записывать их молча. Ниже текст на согласование. Место, если человек одобрит: `.cursor/skills/<имя>/SKILL.md`. Это проектный каталог из документации Cursor, а не правило `.mdc`. Правила `.mdc` остаются для другого механизма и здесь не нужны.

### Черновик `business-requirements`

Предлагаемый путь: `.cursor/skills/business-requirements/SKILL.md`.

```markdown
---
name: business-requirements
description: >-
  Собирает бизнес-требования до brainstorming. Вызывай перед навыком
  brainstorming, когда нужно зафиксировать актора, проблему, BR-ID и
  критерии приёмки без проектирования решения.
---

# Бизнес-требования

Читай контекст, который уже есть: постановку, архитектуру «как есть»,
`docs/pdlc/constraints.yaml`. Не предлагай решение и не выбирай подход.

Веди диалог по одному вопросу. Не назначай BR-ID заранее: следующий номер
появляется, когда человек подтвердил формулировку требования.

Каждое утверждение помечай `FACT`, `ASSUMPTION` или `OPEN QUESTION`.

Когда обязательные разделы заполнены, сохрани файл
`docs/requirements/<YYYY-MM-DD>-tether-policies-requirements.md`
и остановись до явного одобрения человека. После одобрения передай
этот путь в brainstorming.

## Шаблон файла

1. Актор и проблема.
2. Желаемый результат.
3. Таблица: ID | требование | приоритет | критерий приёмки.
4. Бизнес-правила и ограничения, со ссылками на C-n, если они уже есть.
5. Вне рамок.
6. Контекст: факты и допущения.
7. Открытые вопросы.
8. Подсказки по решению. Это не требования.
9. Таблица трассировки: BR -> раздел дизайна -> задачи плана.
   До дизайна и плана ячейки пустые.
```

### Черновик `architecture-decision`

Предлагаемый путь: `.cursor/skills/architecture-decision/SKILL.md`.

```markdown
---
name: architecture-decision
description: >-
  Пишет ADR между одобренным дизайном и планом реализации. Вызывай после
  одобрения дизайна и до writing-plans. Не меняет бизнес-требования.
---

# Архитектурное решение

Вход: одобренный дизайн и `docs/pdlc/constraints.yaml`.
Выход: `docs/adr/0001-tether-policy-enforcement.md`.

Для каждого решения D-n запиши варианты, выбор, последствия и какие
BR-n и C-n оно затрагивает. Не меняй требования. Если решение требует
другой формулировки BR, остановись и вернись к человеку.

В конце файла раздел Decisions: что предложил агент, что принял человек,
что он изменил и почему. Не заполняй решение человека от его имени.
```

## Decisions

| Кто | Что |
|---|---|
| Агент предложил | Поставить Superpowers 7.0.2 копией тега в `~/.cursor/plugins/local/superpowers`, потому что `/add-plugin` из сессии агента недоступен, а документация Cursor разрешает этот каталог. Навыки команды не создавать до отдельного «да». |
| Человек принял | Проверку в новом чате. Текст навыков не правил. Переход к требованиям записан как согласие записать черновик без правок. |
| Человек изменил | Место тестового плана: только чат, не `docs/superpowers/plans/`. Навык это разрешает, если человек задал другое место. |

## Итог проверки

Вопрос этапа 1 закрыт экспортом нового чата. Этап 2 закрыт принятием `C-1`, `C-2` и `C-3`. Черновики навыков записаны в `.cursor/skills/` без изменения формулировок. У обоих файлов агент добавил `disable-model-invocation: true`, чтобы навык подключался по имени, а не на каждое сообщение.
