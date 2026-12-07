# goodbye-green-ci

**A disposable, agent-driven test laboratory. Green CI is a starting point, not proof.**

Локальная лаборатория для исследования собственных или явно разрешённых приложений: агенты и субагенты DeepSeek Harness, автоматическая маршрутизация FreeLLMAPI, Git, JVM, Kotlin, Rust, Ruby, Python и Node.js внутри ограниченного Docker-контейнера. Агентам разрешены команды без постоянных подтверждений. Рабочая директория — `./workspace` относительно этого репозитория, а не домашний каталог пользователя.

Статус: **0.2.0 / cross-platform integration preview**. Конфигурация опирается на документацию upstream; реальные Docker build/up и запросы к облачным моделям в среде подготовки архива не выполнялись. Проверки и ограничения описаны в [VALIDATION.md](docs/VALIDATION.md). Не используйте для недоверенного кода на хосте с критическими активами.

## 1. Установка: Linux или Windows

Обе платформы используют один Dockerfile, одни Linux-контейнеры, одну конфигурацию FreeLLMAPI и одну Python CLI. Установка глобальной команды не требует root/admin. Java, Kotlin, Rust, Ruby, Python и Node для тестируемых проектов уже входят в образ; на хост нужен только Python 3.10+ для CLI и Docker Compose v2 (рекомендуется ≥ 2.24). Желательно 16 GB RAM и 20–35 GB свободного диска (оценка для нескольких JDK, Docker layers и зависимостей; реальные потребности зависят от проектов). Агент ограничен 6 GB по умолчанию.

### 1.1. Наложение обновления 0.2.0 на исходный архив

`goodbye-green-ci-cross-platform-update.zip` содержит **только новые и заменённые файлы**, с корневой папкой `goodbye-green-ci/`. Распакуйте исходный `goodbye-green-ci.zip`, затем update ZIP **в ту же родительскую директорию**, разрешите замену совпадающих файлов. В результате рядом с исходными `compose.yaml`, `config/`, `workspace/` находятся `gbgc.py`, `gbgc`, `gbgc.cmd`. Не создавайте вложенную `goodbye-green-ci/goodbye-green-ci`.

Обновление не содержит `.env`, `secrets/`, `runtime/`, workspace или gateway volume. Если прежний стек уже запущен, сначала остановите его старой командой `./lab down` (без `-v`), сделайте резервную копию. Новый `gbgc init` сохраняет ключи и добавляет отсутствующий `LAB_JAVA=25`. `lab` остаётся совместимым Linux-алиасом. Исходный архив необходим: update сам по себе не является полным проектом.

### 1.2. Linux (Arch/Omarchy, Ubuntu и др.)

Если Docker ещё не установлен, для Arch/Omarchy:

```bash
sudo pacman -S --needed docker docker-compose python unzip
sudo systemctl enable --now docker
docker info
docker compose version
```

На других дистрибутивах используйте [официальную инструкцию Docker Engine](https://docs.docker.com/engine/install/), [Compose](https://docs.docker.com/compose/install/). Доступ к Docker без sudo должен быть заранее настроен; членство в docker group даёт широкие привилегии на хост. Не запускайте CLI от root.

Из родительской папки с двумя ZIP (если ещё не распаковали):

```bash
unzip goodbye-green-ci.zip
unzip -o goodbye-green-ci-cross-platform-update.zip
cd goodbye-green-ci
chmod +x gbgc lab
./gbgc install
```

Команда создаёт launcher `~/.local/bin/gbgc`, который всегда ссылается на эту копию проекта независимо от текущей директории. Если `~/.local/bin` отсутствует в PATH, для Bash/Zsh:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Для постоянного действия добавьте эту строку в `~/.bashrc` или `~/.zshrc`. Для Fish: `fish_add_path ~/.local/bin`. Не требуется менять системный PATH или использовать sudo.

```bash
gbgc --help
gbgc init
gbgc gateway
```

Далее выполните раздел 2. Если проект перемещён, повторите `./gbgc install` из нового расположения. Без установки глобальной команды можно использовать `./gbgc`.

### 1.3. Windows 10/11 (PowerShell, Docker Desktop)

1. Установите [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/) с backend WSL 2 и **Linux containers**. WSL 2 требует аппаратной виртуализации и совместимой версии Windows. При необходимости в PowerShell администратора выполните `wsl --install`, перезагрузите Windows и завершите установку. Запустите Docker Desktop. Не переключайте его в Windows containers. Саму CLI запускайте из обычного PowerShell; Git Bash и отдельная WSL-сессия не нужны.
2. Установите [Python](https://www.python.org/downloads/windows/) 3.10+ (например, `winget install -e --id Python.Python.3.12`), откройте новый PowerShell и проверьте команды:

```powershell
py -3 --version
docker compose version
docker info --format '{{.OSType}}'
```

Последняя команда должна вывести `linux`. Если Python установлен без `py`, launcher использует `python`. Не запускайте Docker CLI с remote Docker context: bind mounts предназначены для локальной машины.

3. Распакуйте оба архива в один приватный локальный каталог (не OneDrive, не сетевой диск и не `C:\Program Files`). Пример, если оба ZIP находятся в Downloads:

```powershell
$parent = Join-Path $env:USERPROFILE 'agent-labs'
New-Item -ItemType Directory -Force $parent | Out-Null
Expand-Archive "$env:USERPROFILE\Downloads\goodbye-green-ci.zip" -DestinationPath $parent
Expand-Archive "$env:USERPROFILE\Downloads\goodbye-green-ci-cross-platform-update.zip" -DestinationPath $parent -Force
Set-Location (Join-Path $parent 'goodbye-green-ci')
.\gbgc.cmd install
$env:Path += ";$env:LOCALAPPDATA\goodbye-green-ci\bin"
gbgc --help
gbgc init
gbgc gateway
```

`install` создаёт launcher в `%LOCALAPPDATA%\goodbye-green-ci\bin` и дописывает этот путь к пользовательскому PATH через реестр (без `setx` и без изменения системного PATH). Обновление текущего PowerShell выполняет строка `$env:Path += ...`; новые окна обычно получают PATH автоматически, при необходимости выйдите из Windows и войдите снова. Launcher запоминает точную директорию проекта. Если она перемещена, повторите `.\gbgc.cmd install` из неё. Без установки используйте `.\gbgc.cmd` или `py -3 gbgc.py`. Для произвольных многострочных задач используйте `gbgc ask --file ...`, чтобы избежать особенностей quoting CMD/PowerShell.

4. Выполните раздел 2 (команды `gbgc` одинаковы). Dashboard и Harness открываются в браузере Windows, `/workspace` в Harness — **Linux-путь внутри контейнера**, физическая папка на Windows — `goodbye-green-ci\workspace`.

Windows bind mounts NTFS могут иметь другие UID/GID, permissions, регистр имён, symlink и скорость I/O; CLI использует UID/GID 1000 для Linux-контейнеров, а не Windows SID. Не используйте права 0777 как средство починки. Проверяйте writable mounts с `gbgc doctor`. Windows host secrets защищены NTFS ACL, а не chmod 0600: храните проект под своим профилем, проверьте `icacls .env` и `icacls secrets`, не давайте доступа другим пользователям и не синхронизируйте их в облако. При проблемах с NTFS/нагрузочными тестами перенесите проект в Linux filesystem WSL 2 и используйте вариант Linux (включите WSL integration Docker Desktop). Это также уменьшит I/O-искажения. Windows/WSL build и runtime пока не проверены в среде подготовки.

Ссылки: [WSL 2 backend](https://docs.docker.com/desktop/features/wsl/), [WSL best practices / filesystem](https://docs.docker.com/desktop/features/wsl/best-practices/).

## 2. Общая настройка после установки на любой ОС

`init` создаёт `.env` с Linux UID/GID (на Windows 1000:1000) и случайным ключом шифрования FreeLLMAPI, папки `runtime/agent-home` и `secrets`, placeholder для токена. Существующие ключи и настройки сохраняются. `.env`, секреты, сессии и пользовательские проекты исключены из Git и Docker build context. Если прежний FreeLLMAPI занимает 3001, установите в `.env` `GATEWAY_PORT=3002` до `gbgc gateway`; для Harness по необходимости `HARNESS_PORT=3081`. Новый gateway имеет отдельный volume и собственный unified key. Не переносите старый ключ автоматически.

### 2.1. Настройка FreeLLMAPI

```bash
gbgc gateway
```

Откройте **http://127.0.0.1:3001** (или свой `GATEWAY_PORT`). Создайте локальную учётную запись, если это первый запуск. Если dashboard требует setup code, посмотрите `gbgc logs freellmapi`; не публикуйте код или логи.

В dashboard откройте **Keys**, добавьте ключи выбранных провайдеров или включите доступные no-key варианты. Проверьте здоровые маршруты и настройте **Fallback Chain**: используйте бесплатные модели с поддержкой tool calling, достаточным контекстом, подходящими условиями обработки данных. Не добавляйте платные или production-ключи, если хотите избежать затрат. Скопируйте **unified API key** из заголовка страницы Keys (`freellmapi-…`). Это ключ вашего локального gateway, а не ключ DeepSeek, NVIDIA, OpenRouter или другого провайдера.

FreeLLMAPI — локальный роутер, а не источник безлимитной бесплатной квоты. Доступность no-key провайдеров, их условия, лимиты, tool calling и цены меняются. Некоторые провайдеры требуют собственную регистрацию и API key. Сам DeepSeek Harness не требует подписки DeepSeek для этого custom provider.

Первоисточники: [FreeLLMAPI](https://github.com/tashfeenahmed/freellmapi), [установка](https://github.com/tashfeenahmed/freellmapi/blob/main/docs/en/install/01-install.md), [API и tool calling](https://github.com/tashfeenahmed/freellmapi/blob/main/docs/en/api/01-rest-api.md), [routing](https://github.com/tashfeenahmed/freellmapi/blob/main/docs/en/architecture/01-routing-and-bandit-scoring.md).

### 2.2. Подключение токена

```bash
gbgc auth
```

Вставьте unified key в скрытый интерактивный ввод. Он сохраняется в `secrets/upstream-auth.conf` (0600 на Linux; NTFS ACL на Windows) и передаётся только контейнеру `relay`. Настоящий токен **не передаётся** контейнеру агента в environment, DSH config или workspace. В Harness используется техническая строка `local-sandbox-not-a-secret`, а nginx подставляет настоящий Bearer token. Не вставляйте настоящий токен в чат агента или Settings Harness.

Повторный `gbgc auth` заменяет токен и пересоздаёт relay. После ротации токена в dashboard повторите команду. Настоящие ключи провайдеров и ключ шифрования gateway хранятся отдельно. Пользователь с правами Docker/хоста может читать эти данные; это не аппаратное хранилище секретов.

### 2.3. Сборка и запуск

```bash
gbgc start
gbgc doctor --live
```

`start` собирает собственный образ агента и запускает Web UI. При первом запуске загружаются Node 24, Temurin JDK 8/17/21/25, Maven, Kotlin, Rust, Ruby, Git, Python, pnpm и DeepSeek Harness. Откройте **http://127.0.0.1:3080** (или свой `HARNESS_PORT`). Если требуется bootstrap/auth URL, используйте `gbgc logs agent` и откройте локальную ссылку из логов; не делитесь ей. `Ctrl+C` прекращает просмотр логов, не останавливает сервисы.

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
gbgc mode isolated
gbgc start
gbgc doctor
# Обратно:
gbgc mode internet
gbgc start
```

`mode` останавливает весь стек и удаляет контейнеры/сети текущей конфигурации без `-v`; gateway volume, workspace, сессии остаются. В isolated mode первый запуск образа DSH может потребовать скачивания компонентов профиля: сначала соберите и запустите internet mode, затем переключитесь. Сборка образа сама по себе требует сеть хоста независимо от режима.

Обе внутренние сети отделены от provider egress. В internet mode агент имеет прямой выход через Docker bridge, **в том числе потенциальный доступ к хосту, LAN и другим доступным адресам**. В isolated mode Docker `internal: true` уменьшает сетевую поверхность, но не является доказательством полной недоступности хоста, DNS или непрямой передачи данных. Облачный inference доступен в обоих режимах. Для строго контролируемого egress используйте отдельную disposable VM с firewall/allowlist, запретом private/metadata адресов и изолированной сетью; см. [SECURITY.md](docs/SECURITY.md). Этот проект не меняет host firewall автоматически.

## 5. Работа с агентами

Из браузера дайте [промпт аудита](prompts/01-audit.md), подставив URL своего разрешённого репозитория. Harness может делегировать задачи встроенным spawn/fork-субагентам и вести дочерние сессии. У субагентов независимый контекст, но **общий контейнер, filesystem, лимиты и сеть**. Не просите одновременно редактировать одни файлы. Начинайте с 2–3 агентов; рост параллелизма упрётся в квоты маршрутизатора, ресурсы и качество tool calling.

Из терминала (после `gbgc start`):

```bash
gbgc shell
# Внутри /workspace:
git clone https://github.com/OWNER/REPOSITORY.git
exit
```

Или полностью агентно, без отдельного терминала для каждого субагента:

```bash
gbgc ask 'Клонируй разрешённый публичный репозиторий https://github.com/OWNER/REPOSITORY.git, запусти baseline и делегируй анализ трём субагентам. Не трогай production.'
gbgc ask --json --file prompts/03-smoke.md
```

Headless использует отдельный DSH_HOME внутри того же sandbox HOME; не запускайте несколько headless-процессов одновременно с общей записью в одни тесты. Для длительных задач используйте Web UI. В stdout JSON режима могут присутствовать конфиденциальные сообщения и результаты инструментов. Вывод сохраняйте в workspace, не отправляйте на внешние лог-сервисы.

Шаблоны: [audit](prompts/01-audit.md), [load/chaos](prompts/02-load-chaos.md), [smoke](prompts/03-smoke.md). [workspace/AGENTS.md](workspace/AGENTS.md) задаёт общую методологию и границы; это инструкции, не enforcement.

### JVM, Python, Node и БД

В контейнере доступны одновременно:

| Toolchain | Команды / версия |
|---|---|
| Java | Temurin JDK 8, 17, 21, 25 (`/opt/jdks/<major>`) |
| Maven | 3.9.11, работает на Java 8+; совместимость конкретных плагинов проверяется отдельно |
| Kotlin/JVM | `kotlinc`, `kotlin` 2.3.0 |
| Rust | `rustc`, `cargo` из официального `rust:1-slim-trixie` (один стабильный toolchain, без rustup) |
| Ruby | Ruby 3.3 из Debian trixie, `gem`, `bundle`, заголовки для native gems |
| Python | Python 3 Debian trixie, pip, venv |
| JavaScript | Node 24, npm, pnpm 10.34.9 |
| Общие | Git, curl, jq, rg, GCC/G++, make, pkg-config, OpenSSL dev |

Выбор JDK для всего контейнера (применяется при `start`, стандарт — 25):

```text
gbgc java 17
gbgc start
gbgc shell
```

Для отдельной команды или интерактивной оболочки (без пересоздания контейнера):

```text
gbgc shell --java 8
```

Внутри sandbox (Linux shell на обеих ОС):

```bash
java -version
with-java 21 mvn test
with-java 17 bash ./gradlew test
with-java 21 kotlinc Main.kt -include-runtime -d main.jar
cargo test
bundle install
bundle exec ruby test/example_test.rb
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

`with-java` меняет `JAVA_HOME` и PATH только для дочернего процесса. Не запускайте современный Gradle или новые Kotlin/Maven-плагины на Java 8 без проверки их требований: JDK для сборки и целевой bytecode — разные вещи. Gradle wrapper загружает свою версию в internet mode. Ruby gems (`GEM_HOME`), Cargo registry (`CARGO_HOME`), Maven/Gradle caches хранятся в sandbox HOME. Rust toolchain из образа read-only; при необходимости добавьте другие версии в Dockerfile. Установка зависимостей из интернета выполняется в internet mode, isolated mode работает с уже доступными зависимостями. Python используйте в venv. Системный rootfs недоступен для apt; добавляйте недостающие пакеты в Dockerfile и пересобирайте образ на хосте.

`gbgc doctor` компилирует и запускает минимальные Java-программы на всех четырёх JDK, Kotlin-программу на JDK 21 и Rust-проект без внешних crates, проверяет Ruby, Bundler, Python venv, Node/pnpm и writable caches. Эти проверки выполняются на вашей машине, не являются уже пройденными при подготовке обновления.

Документация: [Temurin images](https://hub.docker.com/_/eclipse-temurin), [Maven](https://maven.apache.org/download.cgi), [Kotlin compiler](https://kotlinlang.org/docs/command-line.html), [Kotlin 2.3.0](https://github.com/JetBrains/kotlin/releases/tag/v2.3.0), [Rust image](https://hub.docker.com/_/rust), [Ruby/Bundler](https://bundler.io/).

Для локальной PostgreSQL fixture измените `.env`: `LAB_FIXTURES=postgres`, затем `gbgc start`. Данные временные, DB `lab`, user `lab`, password `disposable-lab-only`, адрес `postgres:5432` внутри сети. JDBC: `jdbc:postgresql://postgres:5432/lab`. Сервис не публикует порт. После остановки БД данные могут исчезнуть. Для Redis/других сервисов расширяйте [compose.fixtures.yaml](compose.fixtures.yaml) на хосте. Не передавайте agent Docker socket ради Testcontainers — Testcontainers требует отдельного, доверенного исполнения (например, выделенная VM/runner). Браузерные UI-тесты требуют установки browser binaries/OS libs; Android emulator, GUI, privileged chaos/network injection и nested Docker не входят в образ.

### Автовыбор моделей

`auto` — виртуальный идентификатор FreeLLMAPI. Главный агент и нативные дочерние агенты обычно наследуют выбранный маршрут; убедитесь в UI/логах маршрутизатора, что субагенты используют FreeLLMAPI, а не другой backend. Выбирайте встроенные in-process spawn/fork, не external ACP/Codex/Claude backend. Сторонние плагины могут обойти предполагаемую маршрутизацию. Для стабильных экспериментов выберите модель или заведите в dashboard именованную цепочку `auto:<profile>` и измените `id` модели и `agent-default-model.config.model` в патче. Объявленный `contextWindow: 32768`, `maxTokens: 4096` — консервативная локальная настройка, не гарантированная ёмкость каждой модели в цепочке. При проблемах с контекстом уменьшите цепочку/лимит. API completion и tool-call response проверяет `doctor --live`, фактическое исполнение инструментов и subagents в DSH — smoke prompt. Поддержка tool calling зависит от выбранного провайдера; успешное обычное completion не доказывает её.

## 6. Управление

| Команда | Действие |
|---|---|
| `gbgc install` | зарегистрировать глобальную пользовательскую команду |
| `gbgc java 8/17/21/25` | выбрать JDK для следующего `start` |
| `gbgc shell --java 17` | shell с выбранным JDK без пересоздания |
| `gbgc init` | подготовить .env, локальные папки и секреты |
| `gbgc gateway` | запустить только gateway |
| `gbgc auth` | сохранить/заменить unified key |
| `gbgc build` | собрать образ агента |
| `gbgc start` | собрать и поднять стек |
| `gbgc doctor [--live]` | локальные проверки, опционально реальный completion и tool-call probe |
| `gbgc status` | состояние контейнеров |
| `gbgc logs agent` | логи агента |
| `gbgc shell` | терминал в sandbox |
| `gbgc ask '...'` | агентный запрос без Web UI |
| `gbgc stop` | остановить, сохранить state (кроме tmpfs БД) |
| `gbgc down` | удалить контейнеры и сети, сохранить volume и файлы |
| `gbgc reset-agent` | остановить agent/UI, архивировать sandbox HOME; workspace сохранить |

Ключи, сессии и модели не загружаются в этот архив. Чтобы убрать workspace, сначала `gbgc down`, затем вручную архивируйте/удалите нужные disposable проекты. Нет команды автоматического удаления host-файлов или `docker system prune`.

## 7. Конфигурация и дерево

- [.env.example](.env.example): режим, порты, образы, UID/GID, CPU/RAM/PIDs, PostgreSQL. Изменяйте `.env`, созданный `init`, а не пример. Не меняйте `ENCRYPTION_KEY` после настройки gateway без миграции его БД.
- [compose.yaml](compose.yaml): базовая топология; [compose.internet.yaml](compose.internet.yaml): прямой egress; [compose.fixtures.yaml](compose.fixtures.yaml): тестовые сервисы.
- [docker/agent/Dockerfile](docker/agent/Dockerfile): инструменты, `DSH_VERSION` и системные зависимости; [entrypoint](docker/agent/entrypoint.sh): Web/headless.
- [config/harness.patch.yml](config/harness.patch.yml): provider, model, permission preset. Правки здесь действуют на новые запуски; `gbgc stop && gbgc start`.
- [docker/relay/nginx.conf](docker/relay/nginx.conf): фиксированный upstream и API allowlist.
- [gbgc.py](gbgc.py): единая Python CLI; [gbgc](gbgc) и [gbgc.cmd](gbgc.cmd): локальные launchers; [doctor](tests/doctor.sh): runtime smoke; [static tests](tests/static_check.py): локальная структурная проверка.
- `workspace/`: проекты и отчёты; `runtime/`: HOME агента, кеши и сессии; `secrets/`: токен relay; gateway volume: ключи провайдеров и настройки.

DSH закреплён на `0.2.2-rc.5`, pnpm — `10.34.9`, Maven — `3.9.11`, Kotlin — `2.3.0`; FreeLLMAPI по умолчанию `latest`, Node/Temurin/nginx/Postgres — теги, не immutable digest. Для воспроизводимого окружения после успешного прогона закрепите проверенные image digests и храните lock/manifest версий; не обновляйте вслепую. DSH upstream — developer preview с возможными breaking changes.

## 8. Граница безопасности

Защищаем файлы хоста от **обычного** доступа агента, но не обещаем защиту от kernel escape, уязвимостей Docker/DSH/nginx, ошибочной конфигурации или сетевого доступа. Агент вправе уничтожить workspace и sandbox HOME; субагенты не являются дополнительной границей. FreeLLMAPI отправляет промпты, код и результаты инструментов выбранным внешним провайдерам. Даже без прямого интернета содержимое доступных файлов может покинуть машину через inference. Политики хранения и обучения зависят от провайдера и тарифа; не считайте бесплатную модель конфиденциальной.

**Используйте публичные/санитизированные копии и тестовые данные.** Не монтируйте домашний каталог, SSH agent, ключи GitHub, облачные credentials, сокеты Docker/Podman, базы с реальными данными. Если нужен приватный репозиторий — клонируйте доверенным инструментом на хосте, сделайте очищенную копию без токена/credential helper в workspace. Это не DLP и не security certification.

Подробнее: [модель угроз](docs/SECURITY.md) · [устранение ошибок](docs/TROUBLESHOOTING.md) · [статус проверки](docs/VALIDATION.md).
