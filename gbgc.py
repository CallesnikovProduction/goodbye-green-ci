#!/usr/bin/env python3
"""Native Linux/Windows host CLI. No shell evaluation of .env or task strings."""
import argparse
import getpass
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import warnings

ROOT = Path(__file__).resolve().parent
WINDOWS = os.name == 'nt'
JAVA = ('8', '17', '21', '25')


def fail(message):
    raise SystemExit('ERROR: ' + message)


def linked(path):
    try:
        st = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, 'st_file_attributes', 0) & 0x400)


def safe(path):
    if linked(path):
        fail(f'Symlink/reparse point refused: {path}')
    return path


def atomic(path, content, mode=0o600):
    safe(path)
    fd, name = tempfile.mkstemp(prefix='.gbgc-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as f:
            f.write(content)
        if not WINDOWS:
            os.chmod(name, mode)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def settings():
    path = safe(ROOT / '.env')
    if not path.is_file():
        fail('Run gbgc init first')
    result = {}
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        key, sep, value = line.partition('=')
        if not sep or not re.fullmatch(r'[A-Z][A-Z0-9_]*', key):
            fail('Use simple KEY=value lines in .env (no shell syntax)')
        if key in result:
            fail(f'Duplicate setting: {key}')
        if any(c in value for c in ('$', '"', "'", '\\', '#', '\x00')) or value != value.strip():
            fail(f'Use an unquoted literal value for {key}')
        result[key] = value
    return result


def set_setting(key, value):
    path = safe(ROOT / '.env')
    lines = path.read_text(encoding='utf-8-sig').splitlines()
    found = any(line.startswith(key + '=') for line in lines)
    lines = [f'{key}={value}' if line.startswith(key + '=') else line for line in lines]
    if not found:
        lines.append(f'{key}={value}')
    atomic(path, '\n'.join(lines) + '\n')


def init():
    if not WINDOWS and (os.getuid() == 0 or os.getgid() == 0):
        fail('Run as normal user, not sudo/root')
    for name in ('workspace', 'runtime', 'runtime/agent-home', 'secrets'):
        p = safe(ROOT / name)
        p.mkdir(exist_ok=True)
        if not p.is_dir():
            fail(f'Not a directory: {p}')
        if not WINDOWS and name != 'workspace':
            p.chmod(0o700)
    env = safe(ROOT / '.env')
    if not env.exists():
        template = (ROOT / '.env.example').read_text(encoding='utf-8').splitlines()
        values = {'LAB_UID': '1000' if WINDOWS else str(os.getuid()),
                  'LAB_GID': '1000' if WINDOWS else str(os.getgid()),
                  'ENCRYPTION_KEY': secrets.token_hex(32)}
        atomic(env, '\n'.join(f'{line.partition("=")[0]}={values[line.partition("=")[0]]}'
                              if line.partition('=')[0] in values else line for line in template) + '\n')
    current = settings()
    if 'LAB_JAVA' not in current:
        set_setting('LAB_JAVA', '25')
    auth = safe(ROOT / 'secrets/upstream-auth.conf')
    if not auth.exists():
        atomic(auth, 'proxy_set_header Authorization "Bearer not-configured";\n')
    if not WINDOWS:
        env.chmod(0o600)
        auth.chmod(0o600)
    print(f'Initialized. Workspace: {ROOT / "workspace"}')
    if WINDOWS:
        print('Windows: keep this directory under your private user profile; NTFS ACLs govern host access.')


def install():
    """Install one per-user launcher pointing to this checkout, not cwd."""
    marker = '# goodbye-green-ci managed launcher'
    if WINDOWS:
        import winreg
        base = Path(os.environ['LOCALAPPDATA']) / 'goodbye-green-ci' / 'bin'
        base.mkdir(parents=True, exist_ok=True)
        cmd = base / 'gbgc.cmd'
        launch = base / 'gbgc-launch.py'
        config = base / 'gbgc-project.json'
        if cmd.exists() and 'goodbye-green-ci managed launcher' not in cmd.read_text(encoding='utf-8'):
            fail(f'Existing unrelated launcher: {cmd}')
        # Use JSON for Unicode/spaces in project paths, not cmd source interpolation.
        atomic(config, json.dumps({'script': str(ROOT / 'gbgc.py')}) + '\n')
        atomic(launch, marker + '\nimport json, pathlib, subprocess, sys\np = pathlib.Path(__file__).with_name("gbgc-project.json")\ns = json.loads(p.read_text(encoding="utf-8"))["script"]\nraise SystemExit(subprocess.call([sys.executable, s, *sys.argv[1:]]))\n')
        atomic(cmd, '@echo off\nREM goodbye-green-ci managed launcher\nwhere py >nul 2>nul\nif errorlevel 1 goto python\npy -3 "%~dp0gbgc-launch.py" %*\nexit /b %errorlevel%\n:python\npython "%~dp0gbgc-launch.py" %*\nexit /b %errorlevel%\n')
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, 'Environment', 0, winreg.KEY_READ | winreg.KEY_WRITE) as key:
            try:
                old, typ = winreg.QueryValueEx(key, 'Path')
            except FileNotFoundError:
                old, typ = '', winreg.REG_EXPAND_SZ
            if not any(os.path.normcase(os.path.expandvars(x.rstrip('\\/'))) == os.path.normcase(str(base)) for x in old.split(';')):
                winreg.SetValueEx(key, 'Path', 0, typ, ';'.join(filter(None, (old, str(base)))))
        # Notify Explorer; current terminal still needs an explicit PATH update.
        try:
            import ctypes
            ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x001A, 0, 'Environment', 2, 1000, None)
        except Exception:
            pass
        print('Installed:', cmd)
        print('For current PowerShell: $env:Path += ";$env:LOCALAPPDATA\\goodbye-green-ci\\bin"')
    else:
        base = Path.home() / '.local/bin'
        base.mkdir(parents=True, exist_ok=True)
        cmd = safe(base / 'gbgc')
        if cmd.exists() and marker not in cmd.read_text(encoding='utf-8'):
            fail(f'Existing unrelated launcher: {cmd}')
        atomic(cmd, '#!/bin/sh\n' + marker + '\nexec ' + shlex.quote(sys.executable) + ' ' + shlex.quote(str(ROOT / 'gbgc.py')) + ' "$@"\n', 0o755)
        print('Installed:', cmd)
        if str(base) not in os.environ.get('PATH', '').split(os.pathsep):
            print('Add ~/.local/bin to PATH (README, Linux section).')
    print('Launcher targets:', ROOT)


class Lab:
    def __init__(self):
        self.cfg = settings()
        for name in ('workspace', 'runtime', 'runtime/agent-home', 'secrets'):
            if not safe(ROOT / name).is_dir():
                fail(f'Missing {name}; run gbgc init')
        self.auth_file = safe(ROOT / 'secrets/upstream-auth.conf')
        if not self.auth_file.is_file():
            fail('Run gbgc init first')
        if not re.fullmatch('[0-9a-fA-F]{64}', self.cfg.get('ENCRYPTION_KEY', '')):
            fail('Invalid ENCRYPTION_KEY; do not regenerate existing gateway keys')
        for key in ('LAB_UID', 'LAB_GID'):
            if not self.cfg.get(key, '').isdigit() or int(self.cfg[key]) <= 0:
                fail(f'{key} must be non-root numeric ID')
        self.mode = self.cfg.get('LAB_NETWORK', 'internet')
        if self.mode not in ('internet', 'isolated'):
            fail('LAB_NETWORK must be internet or isolated')
        if self.cfg.get('LAB_JAVA', '25') not in JAVA:
            fail('LAB_JAVA must be 8, 17, 21 or 25')
        # .env settings are authoritative, not ambient variables from other projects.
        self.env = os.environ.copy()
        for key in set(self.cfg) | {'LAB_JAVA', 'COMPOSE_PROJECT_NAME', 'COMPOSE_FILE', 'COMPOSE_PROFILES', 'COMPOSE_ENV_FILES'}:
            self.env.pop(key, None)
        self.dc = ['docker', 'compose', '--env-file', '.env', '-f', 'compose.yaml']
        if self.mode == 'internet':
            self.dc += ['-f', 'compose.internet.yaml']
        self.extra = []
        fixtures = self.cfg.get('LAB_FIXTURES', 'off')
        if fixtures == 'postgres':
            self.dc += ['-f', 'compose.fixtures.yaml']
            self.extra = ['postgres']
        elif fixtures != 'off':
            fail('LAB_FIXTURES must be off or postgres')

    def docker(self):
        if not shutil.which('docker'):
            fail('Install Docker Engine/Desktop with Compose v2')
        subprocess.run(['docker', 'compose', 'version'], cwd=ROOT, env=self.env, check=True, stdout=subprocess.DEVNULL)
        result = subprocess.run(['docker', 'info', '--format', '{{.OSType}}'], cwd=ROOT, env=self.env, check=True, capture_output=True, text=True)
        if result.stdout.strip() != 'linux':
            fail('Docker must be in Linux containers mode')

    def run(self, *args, data=None):
        return subprocess.run([*self.dc, *args], cwd=ROOT, env=self.env, input=data, check=True)

    def auth(self):
        if not sys.stdin.isatty():
            fail('Use an interactive terminal for secret entry')
        with warnings.catch_warnings():
            warnings.simplefilter('error', getpass.GetPassWarning)
            token = getpass.getpass('Unified FreeLLMAPI API key: ')
        if not re.fullmatch(r'freellmapi-[A-Za-z0-9_-]+', token):
            fail('Expected unified freellmapi-… key, not provider key')
        atomic(self.auth_file, f'proxy_set_header Authorization "Bearer {token}";\n')
        del token
        self.run('up', '-d', '--wait', 'freellmapi')
        self.run('up', '-d', '--force-recreate', 'relay')
        print('Key saved outside agent. Run gbgc start, then gbgc doctor --live.')

    def require_auth(self):
        if not re.fullmatch(r'proxy_set_header Authorization "Bearer freellmapi-[A-Za-z0-9_-]+";\s*', self.auth_file.read_text(encoding='utf-8')):
            fail('Run gbgc auth first')

    def execute(self, args):
        cmd = args.command
        self.docker()
        if cmd == 'gateway':
            self.run('up', '-d', '--wait', 'freellmapi')
            print('Dashboard: http://127.0.0.1:' + self.cfg.get('GATEWAY_PORT', '3001'))
        elif cmd == 'auth':
            self.auth()
        elif cmd == 'build':
            self.run('build', 'agent')
        elif cmd == 'start':
            self.require_auth()
            self.run('config', '-q')
            self.run('up', '-d', '--wait', 'freellmapi')
            self.run('build', 'agent')
            self.run('up', '-d', '--remove-orphans', '--wait', '--wait-timeout', '240', 'agent', 'ui', *self.extra)
            print('Harness: http://127.0.0.1:' + self.cfg.get('HARNESS_PORT', '3080'))
            print(f'Network: {self.mode}; Java: {self.cfg.get("LAB_JAVA", "25")}')
        elif cmd == 'doctor':
            self.require_auth()
            self.run('config', '-q')
            self.run('exec', '-T', '-e', f'EXPECTED_NETWORK={self.mode}', 'agent', '/bin/bash', '-s', '--', *(['--live'] if args.live else []), data=(ROOT / 'tests/doctor.sh').read_bytes().replace(b'\r\n', b'\n'))
        elif cmd == 'shell':
            self.run('exec', 'agent', *(['with-java', args.java] if args.java else []), 'bash')
        elif cmd == 'ask':
            self.require_auth()
            task = args.file.read_text(encoding='utf-8-sig') if args.file else ' '.join(args.task)
            if not task.strip():
                fail('Provide a task or --file PATH')
            self.run('exec', '-T', '-e', 'DSH_HOME=/home/lab/.dsh-headless', 'agent', '/usr/local/bin/lab-entrypoint', 'headless', *(['--json'] if args.json else []), '-', data=task.encode('utf-8'))
        elif cmd == 'logs':
            self.run('logs', '--tail=100', '-f', *args.services)
        elif cmd == 'status':
            self.run('ps', '-a')
        elif cmd == 'mode':
            self.run('down', '--remove-orphans')
            set_setting('LAB_NETWORK', args.mode)
            print('Mode saved. Run gbgc start.')
        elif cmd == 'java':
            set_setting('LAB_JAVA', args.version)
            print('Java selection saved. Run gbgc start to apply to agent and new sessions.')
        elif cmd == 'stop':
            self.run('stop')
        elif cmd == 'down':
            self.run('down', '--remove-orphans')
        elif cmd == 'reset-agent':
            self.run('stop', 'ui', 'agent')
            self.run('rm', '-f', 'ui', 'agent')
            home = safe(ROOT / 'runtime/agent-home')
            backup = home.with_name(f'agent-home.backup.{time.strftime("%Y%m%d-%H%M%S")}.{os.getpid()}')
            home.rename(backup)
            home.mkdir(mode=0o700)
            print(f'Previous agent home archived at {backup}; workspace unchanged.')


def main():
    parser = argparse.ArgumentParser(prog='gbgc', description='goodbye-green-ci 0.2.0 — agent testing laboratory')
    sub = parser.add_subparsers(dest='command')
    for name in ('install', 'init', 'gateway', 'auth', 'build', 'start', 'status', 'stop', 'down', 'reset-agent'):
        sub.add_parser(name)
    sub.add_parser('doctor').add_argument('--live', action='store_true')
    sub.add_parser('shell').add_argument('--java', choices=JAVA)
    ask = sub.add_parser('ask')
    ask.add_argument('--json', action='store_true')
    ask.add_argument('--file', type=Path, help='Read UTF-8 task from host file (sent to model)')
    ask.add_argument('task', nargs='*')
    sub.add_parser('logs').add_argument('services', nargs='*')
    sub.add_parser('mode').add_argument('mode', choices=('internet', 'isolated'))
    sub.add_parser('java').add_argument('version', choices=JAVA)
    sub.add_parser('help')
    args = parser.parse_args()
    if args.command in (None, 'help'):
        parser.print_help()
    elif args.command == 'install':
        install()
    elif args.command == 'init':
        init()
    else:
        Lab().execute(args)


if __name__ == '__main__':
    if not WINDOWS:
        os.umask(0o077)
    try:
        main()
    except subprocess.CalledProcessError as exc:
        # Never print command args, which may contain task text.
        print(f'ERROR: Docker/launcher command failed (exit {exc.returncode}).', file=sys.stderr)
        sys.exit(exc.returncode if exc.returncode > 0 else 1)
    except (OSError, getpass.GetPassWarning) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        sys.exit(130)
