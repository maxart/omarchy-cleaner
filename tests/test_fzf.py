"""Real fzf selector checks; package commands and HOME remain isolated fixtures."""
import fcntl
import json
import os
from pathlib import Path
import pty
import select
import shutil
import signal
import struct
import subprocess
import termios
import time
import unittest

import test_cleaner as fixtures


FZF = os.environ.get('CLEANER_TEST_FZF') or shutil.which('fzf')


@unittest.skipUnless(FZF, 'install fzf or set CLEANER_TEST_FZF for real fzf selector checks')
class FzfTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.CleanerTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.desktop('Google Photos')
        stub = self.fixture.bin / 'fzf'
        stub.unlink()
        stub.symlink_to(Path(FZF).resolve())

    def select_item(self, query, wait_after_query, extra_env=None,
                    test_empty_enter=False, winsize=(35, 110)):
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack('HHHH', winsize[0], winsize[1], 0, 0))

        def terminal_session():
            os.setsid()
            fcntl.ioctl(0, termios.TIOCSCTTY, 0)

        code = ('source "$1"; enhanced_select_packages docker docker-buildx opencode '
                '--webapps-- Docker "Google Photos" --npmclis-- codex opencode; '
                'printf "RESULT<%s>|<%s>|<%s>\\n" '
                '"$SELECTED_PACKAGES" "$SELECTED_WEBAPPS" "$SELECTED_NPMCLIS"')
        env = {
            **self.fixture.env,
            'TERM': 'xterm-256color',
            'INSTALLED_PACKAGES': 'docker docker-buildx opencode',
            'STUB_PACKAGE_DESCRIPTIONS': json.dumps({
                'docker': 'Pack, ship and run any application as a lightweight container',
                'docker-buildx': 'Docker Docker Docker plugin',
                'opencode': 'The open source coding agent',
            }),
            **(extra_env or {}),
        }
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

        def read_until(needle, start=0, timeout=10):
            nonlocal output
            deadline = time.monotonic() + timeout
            while needle not in output[start:] and time.monotonic() < deadline:
                if select.select([master], [], [], 0.05)[0]:
                    try:
                        chunk = os.read(master, 65536)
                    except OSError:
                        break
                    if not chunk:
                        break
                    previous = len(output)
                    output += chunk
                    if b'\x1b[6n' in output[max(0, previous - 4):]:
                        os.write(master, b'\x1b[1;1R')
            self.assertIn(needle, output[start:], output.decode(errors='replace'))

        # Wait for initial render and first-row preview before typing.
        read_until(b'Pack, ship and run')
        if query:
            mark = len(output)
            os.write(master, query.encode())
            read_until(wait_after_query.encode(), start=mark)
        if test_empty_enter:
            mark = len(output)
            os.write(master, b'\r')
            read_until(b'Select an item with Tab first', start=mark)
            self.assertIsNone(child.poll())
        mark = len(output)
        os.write(master, b'\t')
        read_until(b'(1)', start=mark)
        os.write(master, b'\r')
        read_until(b'RESULT<')
        self.assertEqual(child.wait(timeout=5), 0)
        self.assertFalse(self.fixture.calls('sudo'))
        self.assertTrue(all(call[1] == '-Qi' for call in self.fixture.calls('pacman')))
        return output.decode(errors='replace')

    def test_exact_docker_name_is_focused_and_empty_enter_does_not_accept(self):
        output = self.select_item(
            '📦 docker',
            wait_after_query='2/7',
            extra_env={'FZF_DEFAULT_OPTS': '--border=double --preview "echo overridden"'},
            test_empty_enter=True,
        )
        self.assertIn('RESULT<docker>|<>|<>', output)

    def test_preview_follows_non_first_focus_and_preserves_space_name(self):
        output = self.select_item(
            '🌐 Google Photos',
            wait_after_query='Photo storage, search and editing',
        )
        self.assertIn('RESULT<>|<Google Photos>|<>', output)

    def test_cli_name_updates_preview_and_does_not_select_same_named_package(self):
        output = self.select_item(
            '⬢ opencode',
            wait_after_query='Open-source coding agent',
        )
        self.assertIn('RESULT<>|<>|<opencode>', output)

    def test_non_posix_login_shell_does_not_break_preview_or_enter(self):
        fake_shell = self.fixture.bin / 'fake-fish'
        fake_shell.write_text('#!/bin/sh\necho "fish: unsupported syntax" >&2\nexit 1\n')
        fake_shell.chmod(0o755)
        output = self.select_item(
            '🌐 Google Photos',
            wait_after_query='Photo storage, search and editing',
            extra_env={'SHELL': str(fake_shell)},
            test_empty_enter=True,
        )
        self.assertNotIn('fish: unsupported syntax', output)
        self.assertIn('RESULT<>|<Google Photos>|<>', output)

    def test_narrow_terminal_flips_preview_and_selects_item(self):
        output = self.select_item(
            '🌐 Google Photos',
            wait_after_query='Photo storage, search and editing',
            winsize=(30, 60),
        )
        self.assertIn('RESULT<>|<Google Photos>|<>', output)
