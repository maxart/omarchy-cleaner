"""Real selector checks; package commands and HOME remain isolated fixtures."""
import fcntl
import json
import os
from pathlib import Path
import pty
import re
import select
import shutil
import signal
import struct
import subprocess
import termios
import time
import unittest

import test_cleaner as fixtures


GUM = os.environ.get('CLEANER_TEST_GUM') or shutil.which('gum')
FZF = os.environ.get('CLEANER_TEST_FZF') or shutil.which('fzf')


class SelectorFixture(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.CleanerTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.desktop('Google Photos')

    def use_binary(self, name, path):
        stub = self.fixture.bin / name
        stub.unlink(missing_ok=True)
        stub.symlink_to(Path(path).resolve())

    def terminal(self, code, env, width=80):
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack('HHHH', 35, width, 0, 0))

        def terminal_session():
            os.setsid()
            fcntl.ioctl(0, termios.TIOCSCTTY, 0)

        child = subprocess.Popen(['bash', '-c', code, 'test', str(fixtures.SCRIPT)],
                                 stdin=slave, stdout=slave, stderr=slave,
                                 preexec_fn=terminal_session,
                                 env=env)
        os.close(slave)

        def cleanup():
            if child.poll() is None:
                os.killpg(child.pid, signal.SIGKILL)
            child.wait()

        self.addCleanup(cleanup)
        output = b''

        def read_until(needle, timeout=10):
            nonlocal output
            deadline = time.monotonic() + timeout
            while needle not in output and time.monotonic() < deadline:
                if select.select([master], [], [], 0.1)[0]:
                    try:
                        chunk = os.read(master, 65536)
                    except OSError:
                        break
                    if not chunk:
                        break
                    # Older gum versions query the terminal before drawing.
                    # Mock the background and cursor replies a terminal would send.
                    previous = len(output)
                    output += chunk
                    for query, reply in ((b'\x1b]11;?\x1b\\', b'\x1b]11;rgb:0000/0000/0000\x1b\\'),
                                         (b'\x1b[6n', b'\x1b[1;1R')):
                        if query in output[max(0, previous - len(query) + 1):]:
                            os.write(master, reply)
            self.assertIn(needle, output, output.decode(errors='replace'))

            return output.decode(errors='replace')

        return master, child, read_until

    def select_item(self, query, inherited_selection='', preview=None, width=80):
        if preview:
            self.use_binary('fzf', FZF)
        else:
            self.use_binary('gum', GUM)
        code = ('source "$1"; enhanced_select_packages docker docker-buildx opencode '
                '--webapps-- Docker "Google Photos" --npmclis-- codex opencode; '
                'printf "RESULT<%s>|<%s>|<%s>\\n" '
                '"$SELECTED_PACKAGES" "$SELECTED_WEBAPPS" "$SELECTED_NPMCLIS"')
        env = {**self.fixture.env, 'TERM': 'xterm-256color', 'GUM_FILTER_SELECTED': inherited_selection}
        if preview:
            env.pop('OMARCHY_CLEANER_SELECTOR')
            options = self.fixture.root / 'fzf-options'
            options.write_text('--filter=opencode\n')
            env['FZF_DEFAULT_OPTS_FILE'] = str(options)
            env.update(SHELL='/bin/false', FZF_DEFAULT_OPTS='--filter=docker',
                       INSTALLED_PACKAGES='docker docker-buildx opencode',
                       STUB_PACKAGE_DESCRIPTIONS=json.dumps({
                           'docker': "Container's $HOME %s",
                           'docker-buildx': 'Docker Docker Docker',
                       }))
        master, child, read_until = self.terminal(code, env, width)
        if preview:
            read_until(b"Container's $HOME %s")
            os.write(master, b'\r')
            read_until(b'Select an item with Tab first')
        else:
            read_until(b'Select items to remove:')
        os.write(master, query.encode())
        if preview:
            read_until(preview)
        else:
            # Let gum finish its asynchronous fuzzy scoring before selecting.
            time.sleep(0.5)
        os.write(master, b'\t')
        time.sleep(0.2)
        os.write(master, b'\r')
        output = read_until(b'RESULT<')
        self.assertEqual(child.wait(timeout=5), 0)
        self.assertFalse(self.fixture.calls('sudo'))
        self.assertEqual(self.fixture.calls('pacman'),
                         [['pacman', '-Qi', '--', 'docker', 'docker-buildx', 'opencode']] if preview else [])
        return output


class PreviewTests(SelectorFixture):
    @unittest.skipUnless(FZF, 'fzf missing')
    def test_live_description_tracks_focus_and_keeps_name_ranking(self):
        version = subprocess.check_output([FZF, '--version'], text=True,
                                          env={**os.environ, 'FZF_DEFAULT_OPTS': '', 'FZF_DEFAULT_OPTS_FILE': ''})
        match = re.match(r'(\d+)\.(\d+)', version)
        if not match or tuple(map(int, match.groups())) < (0, 60):
            self.skipTest('requires fzf 0.60+')
        for query, preview, width, result in [
                ('📦 docker', b'2/7', 110, 'RESULT<docker>|<>|<>'),
                ('Google Photos', b'Photo storage, search and editing', 60, 'RESULT<>|<Google Photos>|<>'),
                ('⬢ opencode', b'Open-source coding agent', 100, 'RESULT<>|<>|<opencode>')]:
            with self.subTest(query=query):
                self.fixture.log.unlink(missing_ok=True)
                self.assertIn(result, self.select_item(query, preview=preview, width=width))


@unittest.skipUnless(GUM, 'gum missing')
class GumTests(SelectorFixture):
    def test_confirmation_waits_past_inherited_timeout_and_enter_declines(self):
        self.use_binary('gum', GUM)
        env = {**self.fixture.env, 'TERM': 'xterm-256color', 'GUM_CONFIRM_TIMEOUT': '100ms'}
        for key, expected in [(b'\r', 1), (b'y', 0)]:
            with self.subTest(key=key):
                master, child, read_until = self.terminal('source "$1"; confirm_action "Continue?"', env)
                read_until(b'Yes')
                time.sleep(0.4)
                self.assertIsNone(child.poll(), 'Gum answered without user input')
                os.write(master, key)
                self.assertEqual(child.wait(timeout=5), expected)

    def test_exact_docker_name_is_focused_without_inherited_preselection(self):
        output = self.select_item('📦 docker', inherited_selection='*')
        self.assertIn('RESULT<docker>|<>|<>', output)

    def test_space_name_and_cli_category_remain_distinct(self):
        output = self.select_item('🌐 Google Photos')
        self.assertIn('RESULT<>|<Google Photos>|<>', output)

    def test_cli_name_does_not_select_same_named_package(self):
        output = self.select_item('⬢ opencode')
        self.assertIn('RESULT<>|<>|<opencode>', output)
