#!/usr/bin/env python3
"""Host CLI tests using a fake Docker CLI; no Docker daemon or provider keys."""
import importlib.util
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('gbgc', SOURCE / 'gbgc.py')
gbgc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gbgc)


class CLITest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='gbgc-test-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'project with spaces'
        self.root.mkdir()
        shutil.copy(SOURCE / '.env.example', self.root)
        (self.root / 'tests').mkdir()
        shutil.copy(SOURCE / 'tests/doctor.sh', self.root / 'tests')
        self.addCleanup(patch.stopall)
        patch.object(gbgc, 'ROOT', self.root).start()
        # Linux root in CI is not the real end user. Exercise non-root init logic.
        if os.name != 'nt':
            patch.object(gbgc.os, 'getuid', return_value=1001).start()
            patch.object(gbgc.os, 'getgid', return_value=1002).start()
        gbgc.init()

    def test_idempotent_and_migrate(self):
        path = self.root / '.env'
        data = path.read_bytes()
        gbgc.init()
        self.assertEqual(data, path.read_bytes())
        secret = gbgc.settings()['ENCRYPTION_KEY']
        path.write_text('\n'.join(x for x in data.decode().splitlines() if not x.startswith('LAB_JAVA='))+'\n')
        gbgc.init()
        self.assertEqual(gbgc.settings()['LAB_JAVA'], '25')
        self.assertEqual(gbgc.settings()['ENCRYPTION_KEY'], secret)
        if os.name != 'nt':
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_mode_and_java(self):
        gbgc.set_setting('LAB_NETWORK', 'isolated')
        gbgc.set_setting('LAB_JAVA', '8')
        gbgc.set_setting('LAB_FIXTURES', 'postgres')
        with patch.dict(os.environ, {'LAB_UID': '0', 'LAB_JAVA': '25', 'ENCRYPTION_KEY': 'evil'}):
            lab = gbgc.Lab()
            self.assertNotIn('compose.internet.yaml', lab.dc)
            self.assertIn('compose.fixtures.yaml', lab.dc)
            self.assertEqual(lab.extra, ['postgres'])
            self.assertNotIn('ENCRYPTION_KEY', lab.env)
            self.assertNotIn('LAB_UID', lab.env)
            self.assertNotIn('LAB_JAVA', lab.env)
        gbgc.set_setting('LAB_NETWORK', 'internet')
        self.assertIn('compose.internet.yaml', gbgc.Lab().dc)

    def test_auth_and_ask_pipe(self):
        lab = gbgc.Lab()
        with self.assertRaises(SystemExit):
            lab.require_auth()
        with patch.object(sys.stdin, 'isatty', return_value=True), patch.object(gbgc.getpass, 'getpass', return_value='freellmapi-test_only'), patch.object(lab, 'run') as run:
            lab.auth()
            self.assertEqual(run.call_count, 2)
            self.assertNotIn('freellmapi-test_only', str(run.call_args_list))
        lab.require_auth()
        task = self.root / 'task.txt'
        task.write_text('Привет\n$HOME "hello" & |', encoding='utf-8')
        with patch.object(lab, 'docker'), patch.object(lab, 'run') as run:
            from argparse import Namespace
            lab.execute(Namespace(command='ask', file=task, json=True, task=[]))
            self.assertEqual(run.call_args.args[-1], '-')
            self.assertEqual(run.call_args.kwargs['data'], task.read_text(encoding='utf-8').encode())
            self.assertIn('--json', run.call_args.args)
            lab.execute(Namespace(command='doctor', live=True))
            self.assertEqual(run.call_args.args[-1], '--live')
            self.assertIsInstance(run.call_args.kwargs['data'], bytes)

    def test_fake_docker(self):
        lab = gbgc.Lab()
        with patch.object(shutil, 'which', return_value='docker'), patch.object(subprocess, 'run') as run:
            run.return_value = subprocess.CompletedProcess([], 0, stdout='linux\n')
            lab.docker()
            self.assertEqual(run.call_count, 2)
            lab.run('ps', '-a')
            self.assertEqual(run.call_args.kwargs['cwd'], self.root)
            self.assertEqual(run.call_args.args[0][-2:], ['ps','-a'])
            run.return_value = subprocess.CompletedProcess([], 0, stdout='windows\n')
            with self.assertRaises(SystemExit):
                lab.docker()

    @unittest.skipIf(os.name == 'nt', 'Linux symlink test')
    def test_refuse_symlink(self):
        (self.root / 'secrets/upstream-auth.conf').unlink()
        (self.root / 'secrets/upstream-auth.conf').symlink_to('/dev/null')
        with self.assertRaises(SystemExit):
            gbgc.Lab()

    @unittest.skipIf(os.name == 'nt', 'Linux launcher test')
    def test_global_launcher(self):
        home = Path(self.temp.name) / 'user home'
        home.mkdir()
        shutil.copy(SOURCE / 'gbgc.py', self.root)
        with patch.object(Path, 'home', return_value=home):
            gbgc.install()
            gbgc.install()
        launcher = home / '.local/bin/gbgc'
        p = subprocess.run([str(launcher), '--help'], cwd=home, capture_output=True, text=True, check=True)
        self.assertIn('goodbye-green-ci 0.2.0', p.stdout)


if __name__ == '__main__':
    unittest.main()
