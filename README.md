# goodbye-green-ci

**A disposable, agent-driven test laboratory. Green CI is a starting point, not proof.**

Локальная лаборатория для исследования собственных или явно разрешённых приложений: агенты и субагенты DeepSeek Harness, автоматическая маршрутизация FreeLLMAPI, Git, JVM, Python и Node.js внутри ограниченного Docker-контейнера. Агентам разрешены команды без постоянных подтверждений. Рабочая директория — `./workspace` относительно этого репозитория, а не домашний каталог пользователя.

Статус: **0.1.0 / integration preview**. Конфигурация опирается на документацию upstream; реальные Docker build/up и запросы к облачным моделям в среде подготовки архива не выполнялись. Проверки и ограничения описаны в [VALIDATION.md](docs/VALIDATION.md). Не используйте для недоверенного кода на хосте с критическими активами.

## 1. Что понадобится

- Linux (включая Omarchy/Arch), Bash, Python 3, Docker Engine с Docker Compose v2 (рекомендуется ≥ 2.24), доступ обычного пользователя к Docker. На macOS/Windows используйте Docker Desktop + подходящую Unix-оболочку; основной сценарий — Linux, Desktop/WSL не проверялись.
- Интернет для сборки и для FreeLLMAPI, примерно 12–20 GB свободного диска (оценка, зависит от образов и зависимостей), желательно 8–16 GB RAM. Контейнер агента по умолчанию ограничен 6 GB.
- Отдельный каталог, **не внутри production-репозитория**. Не запускайте `./lab` через sudo. Членство в группе docker само по себе эквивалентно широким правам на хост; агенту Docker socket не передаётся.

Для Arch/Omarchy, если Docker ещё не установлен:

```bash
sudo pacman -S --needed docker docker-compose python unzip
sudo systemctl enable --now docker
# Если docker info требует root, добавьте себя в группу docker только если
# понимаете её привилегии; выйдите из пользовательской сессии и войдите снова.
docker info
docker compose version
```

Документация: [Docker Engine](https://docs.docker.com/engine/install/), [Compose](https://docs.docker.com/compose/install/), [Docker на Arch](https://wiki.archlinux.org/title/Docker).

## 2. Установка: четыре шага

### 2.1. Распаковка и подготовка

```bash
unzip goodbye-green-ci.zip
cd goodbye-green-ci
chmod +x lab
./lab init
```

`init` создаёт `.env` с UID/GID текущего пользователя и случайным ключом шифрования FreeLLMAPI, папки `runtime/agent-home` и `secrets`, placeholder для токена. Существующие ключи и настройки сохраняются. `.env`, секреты, сессии и пользовательские проекты исключены из Git и Docker build context.

Если у вас уже запущен прежний FreeLLMAPI на 3001, установите в `.env` `GATEWAY_PORT=3002` (и при необходимости `HARNESS_PORT=3081`). Новый стек имеет собственный volume и собственный unified key: старый токен автоматически не переносится. Не удаляйте старый контейнер или его данные.

### 2.2. Настройка FreeLLMAPI

```bash
./lab gateway
```

Откройте **http://127.0.0.1:3001** (или свой `GATEWAY_PORT`). Создайте локальную учётную запись, если это первый запуск. Если dashboard требует setup code, посмотрите `./lab logs freellmapi`; не публикуйте код или логи.

В dashboard откройте **Keys**, добавьте ключи выбранных провайдеров или включите доступные no-key варианты. Проверьте здоровые маршруты и настройте **Fallback Chain**: используйте бесплатные модели с поддержкой tool calling, достаточным контекстом, подходящими условиями обработки данных. Не добавляйте платные или production-ключи, если хотите избежать затрат. Скопируйте **unified API key** из заголовка страницы Keys (`freellmapi-…`). Это ключ вашего локального gateway, а не ключ DeepSeek, NVIDIA, OpenRouter или другого провайдера.

FreeLLMAPI — локальный роутер, а не источник безлимитной бесплатной квоты. Доступность no-key провайдеров, их условия, лимиты, tool calling и цены меняются. Некоторые провайдеры требуют собственную регистрацию и API key. Сам DeepSeek Harness не требует подписки DeepSeek для этого custom provider.

Первоисточники: [FreeLLMAPI](https://github.com/tashfeenahmed/freellmapi), [установка](https://github.com/tashfeenahmed/freellmapi/blob/main/docs/en/install/01-install.md), [API и tool calling](https://github.com/tashfeenahmed/freellmapi/blob/main/docs/en/api/01-rest-api.md), [routing](https://github.com/tashfeenahmed/freellmapi/blob/main/docs/en/architecture/01-routing-and-bandit-scoring.md).

### 2.3. Подключение токена

```bash
./lab auth
```

Вставьте unified key в скрытый интерактивный ввод. Он сохраняется в `secrets/upstream-auth.conf` (0600) и передаётся только контейнеру `relay`. Настоящий токен **не передаётся** контейнеру агента в environment, DSH config или workspace. В Harness используется техническая строка `local-sandbox-not-a-secret`, а nginx подставляет настоящий Bearer token. Не вставляйте настоящий токен в чат агента или Settings Harness.

Повторный `./lab auth` заменяет токен и пересоздаёт relay. После ротации токена в dashboard повторите команду. Настоящие ключи провайдеров и ключ шифрования gateway хранятся отдельно. Пользователь с правами Docker/хоста может читать эти данные; это не аппаратное хранилище секретов.

### 2.4. Сборка и запуск

```bash
./lab start
./lab doctor --live
```

`start` собирает собственный образ агента и запускает Web UI. При первом запуске загружаются Node 24, Temurin JDK 25, Maven, Git, Python, pnpm и DeepSeek Harness. Откройте **http://127.0.0.1:3080** (или свой `HARNESS_PORT`). Если требуется bootstrap/auth URL, используйте `./lab logs agent` и откройте локальную ссылку из логов; не делитесь ей. `Ctrl+C` прекращает просмотр логов, не останавливает сервисы.

В интерфейсе:

1. **Choose workspace** → `/workspace` или `/workspace/имя-проекта`. Это пути **внутри контейнера**, а не хоста.
2. Выберите `FreeLLMAPI (local relay)` → `Auto (free router)`, если выбор не применился автоматически. Провайдер уже задан в [config/harness.patch.yml](config/harness.patch.yml).
3. Проверьте разрешения новой сессии: `Danger full access` / `Full access`. Это отключает внутренние подтверждения DSH; Docker-ограничения остаются. Веб-пресет задаётся патчем и `DSH_PERMISSION_MODE`; сохранённая сессия может иметь прежний режим.
4. Отправьте [smoke prompt](prompts/03-smoke.md). Проверьте, что реально появились файл `workspace/reports/smoke.txt`, результаты инструментов и дочерние сессии. Ответ «всё сделал» сам по себе не доказательство.

Если provider не отображается, см. [TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md). Не переключайтесь на платную DeepSeek модель по умолчанию. Официальные источники: [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness), [релиз 0.2.2-rc.5](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.2.2-rc.5), [custom providers](https://deepseek-harness.github.io/deepseek-harness/en/guide/providers), [CLI](https://github.com/deepseek-ai/deepseek-harness/blob/dsh-v0.2.2-rc.5/docs/cli-help.md), [subagents](https://deepseek-harness.github.io/deepseek-harness/en/reference/subsystems/subagent), [safety notice](https://github.com/deepseek-ai/deepseek-harness/blob/master/SAFETY.md).

## 3. Архитектура

```mermaid
flowchart LR
    U[Локальный браузер] -->|127.0.0.1:3080| W[UI TCP forwarder]
    W -->|lab-internal| A[DeepSeek Harness + subagents]
    A -->|OpenAI-compatible /v1| R[Inference relay]
    R -->|inference-backend / bearer| G[FreeLLMAPI]
    G -->|provider-egress| P[Cloud models]
    U -->|127.0.0.1:3001| G
    A -. internet mode .-> E[GitHub / registries / Internet]
    A --> F[./workspace:rw]
    A --> S[./runtime/agent-home:rw]
    R --> K[./secrets:ro]
```

| Компонент | Роль | Доступ |
|---|---|---|
| `agent` | DSH Web, headless, shell, субагенты | workspace, sandbox HOME, read-only patch; relay |
| `ui` | TCP forwarder без файлов агента и токенов | localhost-порт; соединение только с agent |
| `relay` | nginx, добавляет Bearer, ограничивает API | две внутренние сети, read-only secrets |
| `freellmapi` | маршрутизация и ключи провайдеров | backend, provider egress, отдельный volume, локальный dashboard |
| `postgres` | опциональная disposable БД | только lab-internal, tmpfs |

Inference relay разрешает только `GET /v1/models` и `POST /v1/chat/completions`; никакого `/api`, `/mcp`, произвольного upstream или публичного порта. SSE не буферизуется. Ограничения по умолчанию: 60 запросов/мин с burst 12, 12 одновременных completion-запросов на IP. Это не лимит стоимости/токенов. Настраивается в [nginx.conf](docker/relay/nginx.conf).

UI имеет отдельный TCP forwarder, поскольку актуальный DSH отвергает `--host 0.0.0.0`. В контейнере DSH слушает loopback:3081; socat передаёт соединения с внутреннего 3080. Снаружи публикуется только loopback-порт UI sidecar. Не открывайте этот интерфейс в LAN или Интернет. Модель угроз предполагает доверенного локального пользователя и незащищённые disposable рабочие файлы, а не недоверенного соседа на хосте.

## 4. Сетевые режимы

| Режим | Агент напрямую в Интернет | Модели | Применение |
|---|---|---|---|
| `internet` (по умолчанию) | Да, отдельная bridge-сеть `agent-egress` | Да, через relay | клонирование, сборка, скачивание зависимостей |
| `isolated` | Нет штатного прямого egress | Да, через relay | тесты уже загруженного проекта, offline-cache, ограничение прямых подключений |

```bash
./lab mode isolated
./lab start
./lab doctor
# Обратно:
./lab mode internet
./lab start
```

`mode` останавливает весь стек и удаляет контейнеры/сети текущей конфигурации без `-v`; gateway volume, workspace, сессии остаются. В isolated mode первый запуск образа DSH может потребовать скачивания компонентов профиля: сначала соберите и запустите internet mode, затем переключитесь. Сборка образа сама по себе требует сеть хоста независимо от режима.

Обе внутренние сети отделены от provider egress. В internet mode агент имеет прямой выход через Docker bridge, **в том числе потенциальный доступ к хосту, LAN и другим доступным адресам**. В isolated mode Docker `internal: true` уменьшает сетевую поверхность, но не является доказательством полной недоступности хоста, DNS или непрямой передачи данных. Облачный inference доступен в обоих режимах. Для строго контролируемого egress используйте отдельную disposable VM с firewall/allowlist, запретом private/metadata адресов и изолированной сетью; см. [SECURITY.md](docs/SECURITY.md). Этот проект не меняет host firewall автоматически.

## 5. Работа с агентами

Из браузера дайте [промпт аудита](prompts/01-audit.md), подставив URL своего разрешённого репозитория. Harness может делегировать задачи встроенным spawn/fork-субагентам и вести дочерние сессии. У субагентов независимый контекст, но **общий контейнер, filesystem, лимиты и сеть**. Не просите одновременно редактировать одни файлы. Начинайте с 2–3 агентов; рост параллелизма упрётся в квоты маршрутизатора, ресурсы и качество tool calling.

Из терминала (после `./lab start`):

```bash
./lab shell
# Внутри /workspace:
git clone https://github.com/OWNER/REPOSITORY.git
exit
```

Или полностью агентно, без отдельного терминала для каждого субагента:

```bash
./lab ask 'Клонируй разрешённый публичный репозиторий https://github.com/OWNER/REPOSITORY.git, запусти baseline и делегируй анализ трём субагентам. Не трогай production.'
./lab ask --json "$(cat prompts/03-smoke.md)"
```

Headless использует отдельный DSH_HOME внутри того же sandbox HOME; не запускайте несколько headless-процессов одновременно с общей записью в одни тесты. Для длительных задач используйте Web UI. В stdout JSON режима могут присутствовать конфиденциальные сообщения и результаты инструментов. Вывод сохраняйте в workspace, не отправляйте на внешние лог-сервисы.

Шаблоны: [audit](prompts/01-audit.md), [load/chaos](prompts/02-load-chaos.md), [smoke](prompts/03-smoke.md). [workspace/AGENTS.md](workspace/AGENTS.md) задаёт общую методологию и границы; это инструкции, не enforcement.

### JVM, Python, Node и БД

В образе: Temurin 25, Maven, Node 24/npm/pnpm, Python 3 + venv/pip, Git, curl, jq, rg, build-essential. Gradle запускайте через wrapper `./gradlew`; он загрузит дистрибутив в internet mode. Для Python используйте `python3 -m venv .venv` и `.venv/bin/pip install ...`. Системный rootfs недоступен для apt; добавляйте недостающие системные пакеты в Dockerfile и пересобирайте образ на хосте.

Для локальной PostgreSQL fixture измените `.env`: `LAB_FIXTURES=postgres`, затем `./lab start`. Данные временные, DB `lab`, user `lab`, password `disposable-lab-only`, адрес `postgres:5432` внутри сети. JDBC: `jdbc:postgresql://postgres:5432/lab`. Сервис не публикует порт. После остановки БД данные могут исчезнуть. Для Redis/других сервисов расширяйте [compose.fixtures.yaml](compose.fixtures.yaml) на хосте. Не передавайте agent Docker socket ради Testcontainers — Testcontainers требует отдельного, доверенного исполнения (например, выделенная VM/runner). Браузерные UI-тесты требуют установки browser binaries/OS libs; Android emulator, GUI, privileged chaos/network injection и nested Docker не входят в образ.

### Автовыбор моделей

`auto` — виртуальный идентификатор FreeLLMAPI. Главный агент и нативные дочерние агенты обычно наследуют выбранный маршрут; убедитесь в UI/логах маршрутизатора, что субагенты используют FreeLLMAPI, а не другой backend. Выбирайте встроенные in-process spawn/fork, не external ACP/Codex/Claude backend. Сторонние плагины могут обойти предполагаемую маршрутизацию. Для стабильных экспериментов выберите модель или заведите в dashboard именованную цепочку `auto:<profile>` и измените `id` модели и `agent-default-model.config.model` в патче. Объявленный `contextWindow: 32768`, `maxTokens: 4096` — консервативная локальная настройка, не гарантированная ёмкость каждой модели в цепочке. При проблемах с контекстом уменьшите цепочку/лимит. API completion и tool-call response проверяет `doctor --live`, фактическое исполнение инструментов и subagents в DSH — smoke prompt. Поддержка tool calling зависит от выбранного провайдера; успешное обычное completion не доказывает её.

## 6. Управление

| Команда | Действие |
|---|---|
| `./lab init` | подготовить .env, локальные папки и секреты |
| `./lab gateway` | запустить только gateway |
| `./lab auth` | сохранить/заменить unified key |
| `./lab build` | собрать образ агента |
| `./lab start` | собрать и поднять стек |
| `./lab doctor [--live]` | локальные проверки, опционально реальный completion и tool-call probe |
| `./lab status` | состояние контейнеров |
| `./lab logs agent` | логи агента |
| `./lab shell` | терминал в sandbox |
| `./lab ask '...'` | агентный запрос без Web UI |
| `./lab stop` | остановить, сохранить state (кроме tmpfs БД) |
| `./lab down` | удалить контейнеры и сети, сохранить volume и файлы |
| `./lab reset-agent` | остановить agent/UI, архивировать sandbox HOME; workspace сохранить |

Ключи, сессии и модели не загружаются в этот архив. Чтобы убрать workspace, сначала `./lab down`, затем вручную архивируйте/удалите нужные disposable проекты. Нет команды автоматического удаления host-файлов или `docker system prune`.

## 7. Конфигурация и дерево

- [.env.example](.env.example): режим, порты, образы, UID/GID, CPU/RAM/PIDs, PostgreSQL. Изменяйте `.env`, созданный `init`, а не пример. Не меняйте `ENCRYPTION_KEY` после настройки gateway без миграции его БД.
- [compose.yaml](compose.yaml): базовая топология; [compose.internet.yaml](compose.internet.yaml): прямой egress; [compose.fixtures.yaml](compose.fixtures.yaml): тестовые сервисы.
- [docker/agent/Dockerfile](docker/agent/Dockerfile): инструменты, `DSH_VERSION` и системные зависимости; [entrypoint](docker/agent/entrypoint.sh): Web/headless.
- [config/harness.patch.yml](config/harness.patch.yml): provider, model, permission preset. Правки здесь действуют на новые запуски; `./lab stop && ./lab start`.
- [docker/relay/nginx.conf](docker/relay/nginx.conf): фиксированный upstream и API allowlist.
- [lab](lab): единая CLI-оболочка; [doctor](tests/doctor.sh): runtime smoke; [static tests](tests/static_check.py): локальная структурная проверка.
- `workspace/`: проекты и отчёты; `runtime/`: HOME агента, кеши и сессии; `secrets/`: токен relay; gateway volume: ключи провайдеров и настройки.

DSH закреплён на `0.2.2-rc.5`, pnpm — `10.34.9`; FreeLLMAPI по умолчанию `latest`, Node/Temurin/nginx/Postgres — теги, не immutable digest. Для воспроизводимого окружения после успешного прогона закрепите проверенные image digests и храните lock/manifest версий; не обновляйте вслепую. DSH upstream — developer preview с возможными breaking changes.

## 8. Граница безопасности

Защищаем файлы хоста от **обычного** доступа агента, но не обещаем защиту от kernel escape, уязвимостей Docker/DSH/nginx, ошибочной конфигурации или сетевого доступа. Агент вправе уничтожить workspace и sandbox HOME; субагенты не являются дополнительной границей. FreeLLMAPI отправляет промпты, код и результаты инструментов выбранным внешним провайдерам. Даже без прямого интернета содержимое доступных файлов может покинуть машину через inference. Политики хранения и обучения зависят от провайдера и тарифа; не считайте бесплатную модель конфиденциальной.

**Используйте публичные/санитизированные копии и тестовые данные.** Не монтируйте домашний каталог, SSH agent, ключи GitHub, облачные credentials, сокеты Docker/Podman, базы с реальными данными. Если нужен приватный репозиторий — клонируйте доверенным инструментом на хосте, сделайте очищенную копию без токена/credential helper в workspace. Это не DLP и не security certification.

Подробнее: [модель угроз](docs/SECURITY.md) · [устранение ошибок](docs/TROUBLESHOOTING.md) · [статус проверки](docs/VALIDATION.md).
