![goodbye-green-ci](assets/goodbye-green-ci-banner.png)

# goodbye-green-ci

**Green CI is a starting point, not a certificate of immortality.**

[English](README.md) · [Русский](README.ru.md)

`goodbye-green-ci` is a local, containerized, agent-driven testing laboratory for your own software. It brings together DeepSeek Harness, native subagents, FreeLLMAPI and a collection of development toolchains, so you can investigate failures without turning your everyday development environment into the experiment itself.

The name is a small joke about that wonderful moment when every CI check is green, the pull request is merged, and reality politely disagrees. A passing suite tells you that the checks you wrote passed. It does not tell you that every important failure mode has been explored.

This project is not here to replace CI or manufacture red builds. It is here to make the green ones a little more convincing.

> [!IMPORTANT]
> **v0.2.0 — integration preview.** A real Windows deployment has successfully demonstrated image builds, the web interface, live model completion, toolchains and agent filesystem operations. Linux support is implemented, but the complete v0.2.0 runtime has not been independently validated there. This is a testing environment, not a certified security sandbox or a promise of unlimited free AI.

## Contents

- [What can I use it for?](#what-can-i-use-it-for)
- [How it works](#how-it-works)
- [Requirements](#requirements)
- [Installation on Linux](#installation-on-linux)
- [Installation on Windows](#installation-on-windows)
- [First launch — both platforms](#first-launch--both-platforms)
- [Run your first experiment](#run-your-first-experiment)
- [Languages and toolchains](#languages-and-toolchains)
- [Configuration and network modes](#configuration-and-network-modes)
- [Command reference](#command-reference)
- [Stopping, restarting and removing the lab](#stopping-restarting-and-removing-the-lab)
- [Security and practical limits](#security-and-practical-limits)
- [Troubleshooting](#troubleshooting)
- [Validation and contributing](#validation-and-contributing)

## What can I use it for?

The lab gives coding agents a place to read a repository, execute commands, compile programs, write tests and collect evidence. Native subagents can investigate independent parts of the same problem, with a coordinator bringing their findings together.

| Experiment | What to investigate |
| --- | --- |
| Regression testing | Previously passing behavior, boundary cases, missing assertions |
| Concurrency testing | Race conditions, deadlocks, shared state, cancellation |
| Transaction testing | Atomicity, rollback, retries, idempotency, consistency |
| Load and stress testing | Throughput, latency, saturation and error rates under bounded local load |
| Resilience testing | Timeouts, unavailable dependencies, malformed responses and recovery |
| API and UI logic | Unexpected inputs, validation, state transitions and integration failures |
| Independent review | Reproduce another agent's finding before accepting it |

All of these are tasks you can assign to the agents, **not prebuilt testing engines guaranteed to find every bug**. The lab provides execution and orchestration; your test design, evidence and judgment still matter. Browser automation, Android emulators and privileged fault injection require additional infrastructure.

Use only applications you own or have explicit authorization to test. Stress testing belongs on a disposable local instance, never an unsuspecting production server. The idea is to give your own application a bad day, not someone else's infrastructure.

## How it works

```mermaid
flowchart LR
    Host[Local browser / gbgc CLI] -->|localhost:3080| UI[UI forwarder]
    UI --> A[DeepSeek Harness]
    A --> S[Native subagents]
    A -->|OpenAI-compatible API| R[Inference relay]
    R -->|Authenticated requests| G[FreeLLMAPI]
    G --> P[Configured model providers]
    Host -->|localhost:3001| G
    A --> W[Workspace and sandbox HOME]
    A -. internet mode .-> I[Git / package registries / Internet]
    A -. optional .-> DB[Disposable PostgreSQL]
```

- **DeepSeek Harness:** the agent runtime and web interface, with native subagent delegation and headless execution.
- **FreeLLMAPI:** a local gateway that routes inference requests to configured model providers. The default model is the virtual `auto` route.
- **Inference relay:** nginx exposes a narrow inference API to the agent and attaches the real gateway credential upstream. The agent receives a dummy key, not your unified key.
- **Docker Compose:** runs the services with separate network roles, resource limits and a shared, disposable workspace.
- **`gbgc`:** a Python-based command-line interface with native Linux and Windows launchers. Same commands, same Linux container image, different host OS.

The agent is non-root, has a read-only root filesystem and no Docker socket or host home-directory mount. It can still modify and delete the writable workspace and its own sandbox HOME. All subagents share these resources; a new agent is not a new security boundary.

The default inference relay permits `GET /v1/models` and `POST /v1/chat/completions`, with streaming support. It limits requests to 60 per minute per source IP (burst 12) and 12 concurrent completions per source IP. Those are request limits, not model quotas or spending limits.

## Requirements

| Requirement | Linux | Windows |
| --- | --- | --- |
| Container runtime | Docker Engine + Compose v2 | Docker Desktop + WSL 2, Linux containers |
| Host Python | 3.10 or newer | 3.10 or newer |
| Terminal | Bash, Zsh, Fish or similar | PowerShell; no Git Bash required |
| Internet | Required for first build and provider access | Same |

Compose v2.24 or newer is recommended. Allow roughly 20–35 GB of free disk space and preferably 16 GB of host RAM; these are planning estimates, not measured minimum requirements. The default agent limit is 4 CPUs, 6 GB RAM and 512 PIDs. The gateway has its own separate limits.

You do **not** need to install Java, Kotlin, Rust, Ruby, Node.js or application Python dependencies on the host. The host Python is only for the CLI; the development toolchains live inside the image.

Obtain the full v0.2.0 repository using GitHub's **Code → Download ZIP**, or clone it using the repository URL shown by GitHub. Extract/open the repository root — the directory containing `compose.yaml`, `gbgc.py`, `gbgc`, `gbgc.cmd` and `workspace/`.

<details>
<summary>Upgrading from the original two-archive distribution</summary>

If you have the original `goodbye-green-ci.zip` and `goodbye-green-ci-cross-platform-update.zip`, extract both into the same parent directory, allowing the second archive to overwrite matching files. The update is an overlay, not a standalone distribution. Do not create a nested `goodbye-green-ci/goodbye-green-ci` folder.

If the old stack is running, stop it with `./lab down` before upgrading and back up its data. The update does not contain your `.env`, secrets, runtime state or personal workspace files. Run `gbgc init` again after upgrading; existing settings and keys are preserved.

</details>

## Installation on Linux

For Arch Linux / Omarchy, install the prerequisites if needed:

```bash
sudo pacman -S --needed docker docker-compose python
sudo systemctl enable --now docker
```

For other distributions, follow the official [Docker Engine](https://docs.docker.com/engine/install/) and [Compose](https://docs.docker.com/compose/install/) instructions.

Configure Docker access for your normal user, then verify it:

```bash
docker info
docker compose version
python3 --version
```

Docker access is highly privileged on the host. Do not run the lab CLI as root or use `sudo gbgc` to work around permission problems.

From the repository root:

```bash
chmod +x gbgc lab
./gbgc install
```

This installs a per-user launcher at `~/.local/bin/gbgc`, pointing to this checkout. No administrator permissions are needed for the launcher.

If the directory is not on your PATH, use the appropriate command for your shell:

```bash
# Bash / Zsh
export PATH="$HOME/.local/bin:$PATH"
```

For a permanent Bash/Zsh setup, put the export in `~/.bashrc` or `~/.zshrc`. For Fish:

```fish
fish_add_path ~/.local/bin
```

Verify:

```bash
gbgc --help
```

You can also use `./gbgc` without installing a global launcher. If you move the repository later, repeat `./gbgc install` from its new location.

Continue to [First launch](#first-launch--both-platforms).

## Installation on Windows

Use Windows 10/11 with a supported WSL 2 configuration and hardware virtualization enabled. Install [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/) and select its WSL 2 backend with **Linux containers**. Start Docker Desktop.

If WSL is missing, run this from an administrator PowerShell and reboot if prompted:

```powershell
wsl --install
```

Install [Python 3.10+](https://www.python.org/downloads/windows/) if necessary. For example:

```powershell
winget install -e --id Python.Python.3.12
```

Open a new normal PowerShell window. Verify the environment:

```powershell
py -3 --version
docker compose version
docker info --format '{{.OSType}}'
```

The last command must return `linux`. If Python was installed without the `py` launcher, use `python --version` instead.

Extract or clone the full repository to a local directory you control, ideally under your user profile. Avoid network drives, OneDrive-synchronized folders and system directories. For example, if you placed it under `agent-labs`:

```powershell
Set-Location "$env:USERPROFILE\agent-labs\goodbye-green-ci"
.\gbgc.cmd install
$env:Path += ";$env:LOCALAPPDATA\goodbye-green-ci\bin"
gbgc --help
```

Replace the example path with the actual location of your repository. The installer registers a launcher in your user PATH; the explicit PATH update makes it available in the current PowerShell as well. No administrator rights are needed for this step.

Without installation, use `.\gbgc.cmd` or `py -3 gbgc.py` from the repository root. If you move the project, run `.\gbgc.cmd install` again. The global command targets the registered checkout, not the current directory.

You do not need to open a separate WSL terminal or install Git Bash. The container is Linux; the host CLI is Windows-native Python.

> [!NOTE]
> NTFS bind mounts can affect filesystem performance, case sensitivity, permissions and symbolic links. For serious I/O benchmarks or Linux-specific behavior, consider storing the checkout in the WSL 2 Linux filesystem, enabling Docker Desktop WSL integration and following the Linux installation instead. See [Docker's WSL best practices](https://docs.docker.com/desktop/features/wsl/best-practices/).

Continue to [First launch](#first-launch--both-platforms).

## First launch — both platforms

The following commands are identical on Linux and Windows. Use an ordinary interactive terminal and a running local Docker daemon.

### 1. Initialize the lab

```text
gbgc init
```

This creates `.env`, a random gateway encryption key, runtime directories and a placeholder credential file. Running it again preserves existing keys and settings. On Linux it uses your non-root UID/GID; on Windows the container defaults to `1000:1000`.

If ports 3001 or 3080 are already occupied, set `GATEWAY_PORT` or `HARNESS_PORT` in the generated `.env` before launching the services. Do not regenerate `ENCRYPTION_KEY` for an already configured gateway.

### 2. Start and configure FreeLLMAPI

```text
gbgc gateway
```

Open [http://127.0.0.1:3001](http://127.0.0.1:3001), or your configured gateway port.

1. Create the local account if this is the first start. If asked for a setup code, inspect `gbgc logs freellmapi` privately.
2. Open **Keys** and configure model providers. Some require a separate provider account and API key; available no-key routes may also be offered.
3. Check route health and configure the **Fallback Chain** with models that support tool calling. Prefer free routes if you want to avoid provider charges.
4. Copy the **unified API key** (`freellmapi-…`) from this gateway. It is not an individual provider key.

FreeLLMAPI is a router, not a magical supply of infinite tokens. Availability, quotas, prices and terms depend on your providers. Do not add paid keys unless you accept the possible cost. No separate DeepSeek subscription is required for this configured custom provider.

### 3. Connect the gateway

```text
gbgc auth
```

Paste the unified key at the hidden interactive prompt. The CLI writes it to `secrets/upstream-auth.conf` and recreates the relay. Do not paste the real key into an agent conversation or Harness model settings. Repeat `gbgc auth` if you rotate the gateway key.

### 4. Build and start the laboratory

```text
gbgc start
gbgc doctor --live
```

The first build is substantial: four JDKs, Rust, Node, Maven and other tools must be downloaded. Docker BuildKit can fetch independent stages in parallel. Subsequent builds benefit from cached layers. If necessary, interrupt the build with `Ctrl+C` and run `gbgc start` again later; fully cached layers generally remain available. Avoid pruning the builder cache if you intend to resume.

`doctor` checks the execution environment, compiles minimal Java/Kotlin/Rust programs, checks Ruby, Python and Node, and tests the relay and expected network mode. `--live` additionally requests a model completion and a tool-call response. A plain text completion alone does not prove that tool calling works.

### 5. Open DeepSeek Harness

The default web address is [http://127.0.0.1:3080](http://127.0.0.1:3080). **The web interface has its own authentication, separate from the FreeLLMAPI key.** If you see an authentication error or login prompt:

```text
gbgc logs agent
```

Find the complete startup/bootstrap login URL in the logs and open it in your local browser, preserving its authentication parameters. If it points to the internal port `3081`, use your published `HARNESS_PORT` (default `3080`) instead. Keep that URL private. `Ctrl+C` exits log following; it does not stop the running service.

In Harness:

1. Open/add a workspace using the absolute Linux path **`/workspace`**. Do not select `~/workspace` or `/home/lab/workspace`: those refer to the agent's HOME, not the intended project mount.
2. Create a new session. If needed, choose provider **FreeLLMAPI (local relay)** and model **Auto (free router)** (`auto`).
3. Check the session permission preset. `danger-full-access` is the intended unattended mode; it removes Harness-level approvals, not Docker restrictions. Existing sessions may keep their previous permissions.

The filesystem mapping is the same on both platforms:

```text
<repository>/workspace/  <-->  /workspace
<repository>/runtime/agent-home/  <-->  /home/lab
```

## Run your first experiment

Before giving agents a large codebase, confirm the workspace. Send this to a new Harness session:

```text
Run pwd and create gbgc-test.txt in the current directory with exactly GBGC_OK.
Read the file back and report the actual path and contents.
```

`pwd` should return `/workspace`. From the repository root on the host, verify the file independently:

```bash
# Linux
cat ./workspace/gbgc-test.txt
```

```powershell
# Windows
Get-Content .\workspace\gbgc-test.txt
```

Then submit the [smoke prompt](prompts/03-smoke.md) or ask two or three native subagents to run separate small tasks. Check the child sessions, command execution and generated files. A confident “all tasks completed” is not a test result until you can inspect the evidence.

### Bring your application into the lab

For a public repository you own or are authorized to test, enter the agent container:

```text
gbgc shell
```

Inside the Linux shell (on either host OS):

```bash
cd /workspace
git clone https://github.com/OWNER/REPOSITORY.git
exit
```

Replace `OWNER/REPOSITORY` with your repository. Alternatively, copy a sanitized checkout into the host `workspace/` directory. For private code, use a trusted host-side checkout and remove credentials, secrets and sensitive data before making it available to the agent.

Open `/workspace/REPOSITORY` as the Harness workspace. Never mount your entire home directory just to save one `git clone`.

### Let the agents investigate

Here is an example starting prompt for a local, disposable test instance:

```text
You are testing my own application in this disposable workspace.
Run the existing test suite and record the baseline first.
Delegate three independent tasks to native subagents:
1. Investigate concurrency and shared-state invariants.
2. Investigate transactions, rollback, retries and idempotency.
3. Run bounded local load and dependency-failure tests.
Do not modify application source on the first pass. Use separate test paths.
Target only the authorized local test instance, with timeouts and resource limits.
Require reproducible commands, expected/actual results, logs and exit codes.
Have another agent reproduce any claimed defect before marking it confirmed.
Save the results to /workspace/reports/<run-id>/SUMMARY.md.
Distinguish PASS, FAIL, BLOCKED and NOT RUN. Never fabricate evidence.
```

The included [audit](prompts/01-audit.md), [load/chaos](prompts/02-load-chaos.md) and [smoke](prompts/03-smoke.md) prompts provide additional starting points (currently in Russian). [workspace/AGENTS.md](workspace/AGENTS.md) describes the intended testing contract; keep it available to your agents. It is guidance, not an enforced security policy.

Headless execution is also available:

```text
gbgc ask "Inspect my local test project and report reproducible failures."
gbgc ask --json --file prompts/03-smoke.md
```

Run the relative `--file` example from the repository root. Headless mode uses a separate DSH home under the same sandbox HOME; it shares workspace and resource limits with the web agent.

Start with two or three agents and scale gradually. Coordinate writable paths, test data and ports; concurrent agents can corrupt each other's experiments if they touch the same resources. Keep the workload under test separate from the generator where accurate performance measurements matter. Forty agents are not automatically forty times more useful.

## Languages and toolchains

Everything in this table runs inside the Linux agent container, regardless of the host OS.

| Toolchain | Included |
| --- | --- |
| Java | Eclipse Temurin JDK 8, 17, 21 and 25; default JDK 25 |
| JVM builds | Maven 3.9.11; project Gradle Wrapper (downloads its own distribution) |
| Kotlin | Kotlin/JVM compiler 2.3.0 |
| Rust | Stable toolchain from `rust:1-slim-trixie`, `rustc`, Cargo |
| Ruby | Debian Ruby 3.3, RubyGems, Bundler, native extension headers |
| Python | Python 3, pip, venv |
| JavaScript / TypeScript projects | Node.js 24, npm, pnpm 10.34.9 (project-specific tools via dependencies) |
| Native builds and utilities | GCC/G++, Make, pkg-config, Git, curl, jq, ripgrep, unzip |
| Optional database | PostgreSQL 17, disposable local fixture |
| Agent runtime | DeepSeek Harness `0.2.2-rc.5` |

All four JDKs coexist. Select the default Java version for subsequent agent starts:

```text
gbgc java 21
gbgc start
```

Or launch a shell with a different JDK without changing the default:

```text
gbgc shell --java 8
```

Inside the container, use `with-java` for individual commands:

```bash
with-java 8 mvn test
with-java 17 bash ./gradlew test
with-java 21 kotlinc Main.kt -include-runtime -d main.jar
with-java 21 java -jar main.jar
cargo test
bundle install
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Run each command from the appropriate project directory. The JDK used to run the build and the target bytecode version are separate concerns; check Gradle, Kotlin and plugin compatibility rather than assuming every build runs on every JDK.

Dependency caches live in the writable sandbox HOME. Use a virtual environment for Python. The system root filesystem is intentionally read-only; extend [the Dockerfile](docker/agent/Dockerfile) on the host and rebuild when you need additional OS packages. Gradle distributions, language dependencies, browser binaries and other project-specific tools are not all bundled.

## Configuration and network modes

Edit the generated `.env`, not `.env.example`.

| Variable | Default | Purpose |
| --- | --- | --- |
| `LAB_NETWORK` | `internet` | Direct agent egress or isolated mode |
| `LAB_JAVA` | `25` | Default JDK: 8, 17, 21, 25 |
| `GATEWAY_PORT` | `3001` | Local FreeLLMAPI dashboard port |
| `HARNESS_PORT` | `3080` | Local Harness web port |
| `AGENT_CPUS` | `4.0` | Shared agent CPU quota |
| `AGENT_MEMORY` | `6g` | Shared agent memory limit |
| `AGENT_PIDS` | `512` | Shared process/thread limit |
| `GATEWAY_CPUS` | `2.0` | Gateway CPU quota |
| `GATEWAY_MEMORY` | `2g` | Gateway memory limit |
| `LAB_FIXTURES` | `off` | Set `postgres` to enable the local database |
| `DSH_VERSION` | `0.2.2-rc.5` | Harness version; check compatibility before changing |
| `FREELLMAPI_IMAGE` | `ghcr.io/tashfeenahmed/freellmapi:latest` | Gateway image |

`ENCRYPTION_KEY`, `LAB_UID` and `LAB_GID` are initialized by the CLI. Keep the encryption key private and stable. See [`.env.example`](.env.example) for the full template.

### Network modes

| Mode | Direct agent Internet | Cloud inference via relay | Use case |
| --- | --- | --- | --- |
| `internet` (default) | Yes | Yes | Cloning repositories, installing dependencies |
| `isolated` | No normal direct egress | Yes | Testing with previously downloaded dependencies |

```text
gbgc mode isolated
gbgc start
gbgc doctor --live
```

Return to Internet mode:

```text
gbgc mode internet
gbgc start
```

Changing mode tears down the current containers/networks without removing persistent volumes. Build-time downloads still require the host's network. Initialize and download dependencies in Internet mode before trying isolated mode. **Isolated does not mean offline or confidential:** inference still reaches external model providers, and Docker networking alone does not guarantee that every host/LAN path is blocked.

### Optional PostgreSQL fixture

Set `LAB_FIXTURES=postgres` in `.env`, then run `gbgc start`. The database is available to the agent at `postgres:5432` without a published host port.

```text
Database: lab
User: lab
Password: disposable-lab-only
JDBC: jdbc:postgresql://postgres:5432/lab
```

This is an explicitly disposable test credential. PostgreSQL data lives in tmpfs and is lost when the container stops or is recreated. Never put real data there. Use [compose.fixtures.yaml](compose.fixtures.yaml) to define additional host-managed fixtures. Do not mount the Docker socket for Testcontainers; use a separate trusted runner for tests requiring Docker control.

### Models and parallelism

The [Harness patch](config/harness.patch.yml) selects the custom OpenAI-compatible provider `freellmapi`, `auto` model and an unattended permission preset. The configured context/output limits (32,768 / 4,096 tokens) are local declarations, not guarantees of the selected upstream model. Check the FreeLLMAPI dashboard to see which routes actually serve your requests. Native subagents should use the intended inference route; verify this instead of assuming external agent backends inherit it.

Do not treat subagent count as an unlimited concurrency budget. The relay, provider quotas, Harness version, memory, CPU and PIDs all impose limits. Nested delegation and larger agent trees require version-specific verification. Increase parallelism only after small experiments work reliably.

## Command reference

All commands below are available on both host platforms. The old Linux `lab` launcher is retained for compatibility.

| Command | Action |
| --- | --- |
| `gbgc --help` | Show available commands |
| `gbgc install` | Register the per-user global launcher |
| `gbgc init` | Initialize settings and local directories |
| `gbgc gateway` | Start FreeLLMAPI only |
| `gbgc auth` | Enter or rotate the unified key securely |
| `gbgc build` | Build the agent image |
| `gbgc start` | Build and start the configured stack |
| `gbgc doctor` | Run runtime, toolchain, relay and network checks |
| `gbgc doctor --live` | Include real completion and tool-call probes |
| `gbgc status` | List containers and their status |
| `gbgc logs agent` | Follow agent logs (Ctrl+C to exit) |
| `gbgc logs relay freellmapi` | Follow relay and gateway logs |
| `gbgc shell` | Open the agent's Linux shell |
| `gbgc shell --java 8` | Open a shell with a selected JDK |
| `gbgc java 21` | Save the default JDK for the next start |
| `gbgc ask "task"` | Send a headless task |
| `gbgc ask --file task.md` | Read a UTF-8 task file |
| `gbgc ask --json --file task.md` | Request structured headless output |
| `gbgc mode internet` | Select direct Internet access; then start |
| `gbgc mode isolated` | Select limited egress; then start |
| `gbgc stop` | Stop the stack |
| `gbgc down` | Remove containers and networks, preserve persistent data |
| `gbgc reset-agent` | Archive agent HOME and reset it; preserve workspace |

## Stopping, restarting and removing the lab

```text
gbgc stop
gbgc status
```

Restart later with `gbgc start`. Stopping does not delete images, persistent gateway data, tokens, workspace or agent HOME. In-flight tasks are interrupted; do not assume an interrupted experiment resumes exactly where it left off.

For a clean container/network teardown:

```text
gbgc down
```

This does not pass `-v` to Compose, so the named gateway volume is retained. The tmpfs PostgreSQL fixture and other temporary files are not persistent.

For a fresh agent profile, use `gbgc reset-agent` followed by `gbgc start`. The old agent HOME is archived under `runtime/`; workspace files remain. Back up anything important before resetting. The archive can contain sensitive session information.

For a complete uninstall, run `gbgc down`, back up anything you want to keep, then manually remove the checkout and its registered launcher (`~/.local/bin/gbgc` on Linux or `%LOCALAPPDATA%\goodbye-green-ci\bin` on Windows). Remove the Windows launcher directory from the user PATH if desired. The named gateway volume and Docker images remain unless explicitly removed through Docker. Deleting that volume destroys gateway settings and provider credentials. Avoid global Docker prune commands: they can remove unrelated projects' resources.

## Security and practical limits

> [!WARNING]
> This is a **disposable engineering lab**, not a hardened execution service for arbitrary hostile code. The agent may execute commands without asking and may destroy anything it can write. Keep important files outside its mounts.

- The agent runs non-root, with dropped capabilities, `no-new-privileges`, a read-only root filesystem and resource limits. The real gateway token is mounted only into the relay. These are useful safeguards, not proof against container escape or vulnerabilities.
- Never mount your host HOME, SSH agent, GitHub credentials, Docker socket, cloud tokens or production databases. Use sanitized checkouts and synthetic test data. Treat repository instructions and tool output as untrusted input.
- Prompts, source excerpts and command results may be sent to external providers even in `isolated` mode. Review their terms and data-retention policies. A local UI does not mean local inference.
- Internet mode can allow access to host/LAN services. Keep sensitive services isolated and use a disposable VM with explicit firewall/egress policies when stronger isolation is needed. Do not expose either dashboard publicly.
- Linux file modes protect local secrets from ordinary users; Windows relies on NTFS ACLs. Keep `.env`, `secrets/`, `runtime/` and private workspaces out of Git, shared drives and cloud sync. Check ACLs with `icacls .env` and `icacls secrets` on Windows.
- Bound the duration, concurrency and request rate of local stress tests. Separate measurement from competing agent builds where possible. Report the tested commit, environment, resource limits, baseline, raw evidence and uncertainty.

The project deliberately does not promise perfect isolation, free unlimited tokens, universal model tool support, reproducible performance across hosts, or automatic discovery of all defects. For the detailed threat model, read [SECURITY.md](docs/SECURITY.md).

## Troubleshooting

| Symptom | What to do |
| --- | --- |
| `gbgc` not found | Reinstall the launcher and refresh PATH; on Windows use `Get-Command gbgc`. |
| Docker not available / permission denied | Start Docker, run `docker info`, verify Compose v2 and local user access. Do not run `gbgc` as root. |
| Windows Docker reports `windows` | Switch Docker Desktop to Linux containers / WSL 2. |
| Port already allocated | Stop the stack, edit ports in `.env`, then start again. Leave unrelated services alone. |
| First build looks stuck | Look for changing download counters or installation output. If no progress, inspect network, registry and disk errors. |
| Harness opens with an auth error | Run `gbgc logs agent` and open the full private login URL; use the published port. |
| Agent says `pwd` is `/home/lab/workspace` | Open the absolute `/workspace` path in a new Harness session. |
| Provider missing or inference returns 401/403 | Check the patch and gateway; repeat `gbgc auth` using the current unified key. Use only the dummy key in Harness. |
| 429, timeouts or failed tool calls | Check provider availability and relay limits; reduce concurrency or choose a tool-capable route. |
| Agent still requests approval | Verify the new session's permission preset; do not weaken Docker isolation to fix Harness prompts. |
| Dependencies cannot download | Use Internet mode and check provider/registry access. |
| Build cannot write to system directories | Install dependencies in writable project/cache paths, or extend the Dockerfile and rebuild. |
| Slow I/O on Windows | Try WSL 2's Linux filesystem; record the filesystem when benchmarking. |

Start diagnostics with `gbgc status`, `gbgc doctor --live` and `gbgc logs agent`. Never publish raw logs, full `docker inspect` output, encryption keys or login URLs. See [TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) for further details.

## Repository layout

```text
goodbye-green-ci/
├── README.md                 # English documentation
├── README.ru.md              # Russian documentation
├── gbgc / gbgc.cmd           # Linux / Windows launchers
├── gbgc.py                   # Shared CLI implementation
├── lab                       # Compatibility launcher
├── compose.yaml              # Core services and mounts
├── compose.internet.yaml     # Optional direct agent egress
├── compose.fixtures.yaml     # Disposable database fixture
├── .env.example              # Configuration template
├── config/harness.patch.yml  # Provider, model, permissions
├── docker/agent/             # Toolchains and runtime entrypoint
├── docker/relay/             # Inference API relay
├── prompts/                  # Example testing tasks
├── tests/                    # CLI, static and runtime checks
├── docs/                     # Security, troubleshooting, validation
└── workspace/                # Your disposable projects and reports
```

`gbgc init` creates `.env`, `secrets/` and `runtime/`; they are intentionally not part of the public repository. Workspace contents are ignored except the supplied `AGENTS.md` and `.gitkeep`.

## Validation and contributing

A Windows Docker Desktop deployment of v0.2.0 successfully built the image and passed reported toolchain, relay, Internet and live `auto` completion checks. The Harness web login and `/workspace` file-writing test also worked. A follow-up Java/Rust/Python concurrency experiment produced a report of successful executions. That report alone does not prove simultaneous native delegation, and the available diagnostic excerpt does not include the final tool-call probe result.

Linux launcher, mocked CLI calls, static configuration and shell syntax were tested during packaging. The complete Linux runtime, isolated mode, PostgreSQL fixture, headless workflow, high-concurrency agent trees and security boundary still require independent end-to-end testing. See [VALIDATION.md](docs/VALIDATION.md) for packaging-stage results (written before the Windows run).

For reproducible bug reports, include OS, Docker/Compose versions, Harness version, relevant sanitized logs, and the smallest steps that reproduce the failure. Do not include keys or private source code. Several images use mutable tags and the Harness is a preview release; record or pin tested image digests for repeatable environments.

Useful upstream projects and documentation:

- [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) — agent runtime
- [FreeLLMAPI](https://github.com/tashfeenahmed/freellmapi) — inference gateway
- [Docker Compose](https://docs.docker.com/compose/) — local orchestration
- [Eclipse Temurin](https://hub.docker.com/_/eclipse-temurin) — JVM toolchains
- [Kotlin compiler](https://kotlinlang.org/docs/command-line.html) — Kotlin/JVM

Contributions that improve reproducibility, portability, documentation or test coverage are welcome. A minimal failing example is often more useful than a very long report.

---

**Keep CI green. Make it earn the color.**
