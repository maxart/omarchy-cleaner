"""Destructive paths run only with disposable homes and stubbed system commands."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'omarchy-cleaner.sh'
FIXTURES = Path(__file__).with_name('fixtures')
CATALOGUES = json.loads((FIXTURES / 'catalogues.json').read_text())
V404_CLI_PACKAGES = {cli['command']: cli['package'] for cli in CATALOGUES['v4.0.4']['clis']}
STUB = r'''
import json, os, pathlib, subprocess, sys, textwrap
name = pathlib.Path(sys.argv[0]).name
args = sys.argv[1:]
with open(os.environ['CALL_LOG'], 'a') as log:
    log.write(json.dumps([name, *args]) + '\n')
if name == 'fzf':
    if args == ['--version']:
        pathlib.Path(os.environ['CALL_LOG'] + '.fzf-version-env').write_text(json.dumps({
            'FZF_DEFAULT_OPTS': os.environ.get('FZF_DEFAULT_OPTS', 'unset'),
            'FZF_DEFAULT_OPTS_FILE': os.environ.get('FZF_DEFAULT_OPTS_FILE', 'unset'),
        }))
        print(os.environ.get('STUB_FZF_VERSION', '0.46.0 (stub)'))
        sys.exit(int(os.environ.get('STUB_FZF_VERSION_RESULT', '0')))
    rows = sys.stdin.read().splitlines()
    pathlib.Path(os.environ['CALL_LOG'] + '.filter').write_text(''.join(row + '\n' for row in rows))
    pathlib.Path(os.environ['CALL_LOG'] + '.fzf-env').write_text(json.dumps({
        'FZF_DEFAULT_OPTS': os.environ.get('FZF_DEFAULT_OPTS', 'unset'),
        'FZF_DEFAULT_OPTS_FILE': os.environ.get('FZF_DEFAULT_OPTS_FILE', 'unset'),
        'SHELL': os.environ.get('SHELL', 'unset'),
        'BASH_ENV': os.environ.get('BASH_ENV', 'unset'),
    }))
    if 'FZF_RESULT' in os.environ:
        result = int(os.environ['FZF_RESULT'])
    elif os.environ.get('FILTER_RESULT') == '1':
        result = 130
    else:
        result = int(os.environ.get('FILTER_RESULT', '0'))
    picked = []
    for wanted in filter(None, os.environ.get('FILTER_SELECTION', '').split('\n')):
        picked += [row for row in rows
                   if row.split('\t', 1)[0] == wanted or row.split('\t', 1)[0].startswith(wanted + ' ')][:1]
    print('\n'.join(picked))
    sys.exit(result)
elif name == 'gum':
    if args[0] == 'spin':
        command = args[args.index('--') + 1:]
        if command[0] == 'sleep': sys.exit(0)
        sys.exit(subprocess.run(command).returncode)
    if args[0] == 'filter':
        rows = sys.stdin.read().splitlines()
        pathlib.Path(os.environ['CALL_LOG'] + '.filter').write_text(''.join(row + '\n' for row in rows))
        pathlib.Path(os.environ['CALL_LOG'] + '.filter-env').write_text(os.environ.get('GUM_FILTER_SELECTED', 'unset'))
        # Pick exact display rows; fuzzy ranking is tested separately with real gum.
        picked = []
        for wanted in filter(None, os.environ.get('FILTER_SELECTION', '').split('\n')):
            picked += [row for row in rows if row == wanted or row.startswith(wanted + ' ')][:1]
        print('\n'.join(picked))
        sys.exit(int(os.environ.get('FILTER_RESULT', '0')))
    if args[0] == 'confirm': sys.exit(int(os.environ.get('CONFIRM_RESULT', '1')))
    print(' '.join(args))
elif name == 'sudo':
    if args[-1] == 'true': sys.exit(int(os.environ.get('SUDO_RESULT', '0')))
    sys.exit(subprocess.run(args).returncode)
elif name == 'pacman':
    if args[0] == '-Qi':
        names = [arg for arg in args[1:] if arg != '--']
        installed = os.environ.get('INSTALLED_PACKAGES', '').split()
        descriptions = json.loads(os.environ.get('STUB_PACKAGE_DESCRIPTIONS', '{}'))
        if '--' in args:
            with open(os.environ['CALL_LOG'] + '.pacman-env', 'a') as env_log:
                env_log.write('LC_ALL=' + os.environ.get('LC_ALL', '') + ' COLUMNS=' + os.environ.get('COLUMNS', '') + '\n')
        # Like pacman, wrap values to a positive COLUMNS, even into a pipe, with
        # continuation lines indented to the 18-column value position.
        columns = os.environ.get('STUB_PACMAN_WRAP') or os.environ.get('COLUMNS', '')
        width = int(columns) - 18 if columns.isdigit() and int(columns) > 18 else 0
        for package in names:
            if package in installed:
                description = descriptions.get(package, 'Test package ' + package)
                if width:
                    description = ('\n' + ' ' * 18).join(textwrap.wrap(description, width))
                print('Name            : ' + package + '\nVersion         : 1.0-1\nDescription     : '
                      + description + '\nArchitecture    : x86_64\n')
            else:
                print("error: package '" + package + "' was not found", file=sys.stderr)
        sys.exit(0 if names and set(names) <= set(installed) else 1)
    if args[:2] == ['-Rs', '--print']:
        # Dry run: report installed packages outside the targets that need one.
        with open(os.environ['CALL_LOG'] + '.dry-run-locale', 'a') as locale_log:
            locale_log.write(os.environ.get('LC_ALL', '') + '\n')
        if os.environ.get('STUB_DRY_RUN_ERROR'):
            print('error: ' + os.environ['STUB_DRY_RUN_ERROR'], file=sys.stderr)
            sys.exit(1)
        targets = args[args.index('--') + 1:]
        required_by = json.loads(os.environ.get('STUB_REQUIRED_BY', '{}'))
        broken = [(target, needer) for target in targets
                  for needer in required_by.get(target, []) if needer not in targets]
        if broken:
            print('error: failed to prepare transaction (could not satisfy dependencies)', file=sys.stderr)
            for target, needer in broken:
                print(f":: removing {target} breaks dependency '{target}' required by {needer}", file=sys.stderr)
            sys.exit(1)
        assert args[2:4] == ['--print-format', '%n']
        sequence = json.loads(os.environ.get('STUB_PLAN_SEQUENCE', '[]'))
        index = len(pathlib.Path(os.environ['CALL_LOG'] + '.dry-run-locale').read_text().splitlines()) - 1
        plan = sequence[min(index, len(sequence) - 1)] if sequence else (
            targets + os.environ.get('STUB_EXTRA_DEPENDENCIES', '').split())
        print(os.environ.get('STUB_PLAN_OUTPUT', '\n'.join(plan)))
        sys.exit(0)
    sys.exit(int(os.environ.get('PACMAN_RESULT', '0')))
elif name in ('omarchy-webapp-remove', 'omarchy-tui-remove'):
    result = int(os.environ.get('HELPER_RESULT', '0'))
    if result == 0:
        (pathlib.Path.home() / '.local/share/applications' / (args[0] + '.desktop')).unlink()
    sys.exit(result)
elif name == 'omarchy-install-hermes-cli':
    assert args == ['--owns'], 'Only the read-only ownership query is allowed'
    stub = pathlib.Path.home() / '.local/bin/hermes'
    sys.exit(0 if not stub.is_symlink() and '# Written by omarchy-install-hermes-cli.' in stub.read_text().splitlines() else 1)
'''


class CleanerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='cleaner-tests-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.home = self.root / "user's home"
        self.bindings = self.home / '.config/hypr/bindings.lua'
        self.bindings.parent.mkdir(parents=True)
        self.bindings.write_text('')
        (self.home / '.local/bin').mkdir(parents=True)
        (self.home / '.local/share/applications').mkdir(parents=True)
        self.upstream = self.root / 'omarchy'
        packaged = self.upstream / 'default/hypr/bindings/applications.lua'
        packaged.parent.mkdir(parents=True)
        shutil.copyfile(FIXTURES / 'applications.lua', packaged)
        self.packaged = packaged
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        self.log = self.root / 'calls.jsonl'
        for name in ('fzf', 'gum', 'sudo', 'pacman', 'omarchy-webapp-remove',
                     'omarchy-tui-remove', 'omarchy-install-hermes-cli', 'clear'):
            path = self.bin / name
            path.write_text('#!' + sys.executable + '\n' + STUB)
            path.chmod(0o755)
        self.env = {**os.environ, 'HOME': str(self.home), 'OMARCHY_PATH': str(self.upstream),
                    'OMARCHY_MISE_CONFIG_PATH': str(self.root / 'omarchy-tools.toml'),
                    'PATH': str(self.bin) + ':/usr/bin:/bin', 'CALL_LOG': str(self.log),
                    'LC_ALL': 'C.UTF-8', 'COLUMNS': '100'}

    def run_bash(self, code, expected=0, timeout=30, **environment):
        result = subprocess.run(['bash', '-c', 'source "$1"\n' + code, 'test', str(SCRIPT)],
                                env={**self.env, **environment}, capture_output=True, text=True,
                                timeout=timeout)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout

    def calls(self, name):
        if not self.log.exists():
            return []
        return [row for row in map(json.loads, self.log.read_text().splitlines()) if row[0] == name]

    def install_mise(self, package='codex', command='codex'):
        subprocess.run(['bash', str(FIXTURES / 'mise-install.sh'), package, command],
                       env=self.env, check=True)
        return self.home / '.local/bin' / command

    def desktop(self, name, content=None):
        path = self.home / '.local/share/applications' / (name + '.desktop')
        path.write_text(content or CATALOGUES['v4.0.2']['desktops'][name])
        return path

    def test_catalogue_covers_upstream_and_retains_old_entries(self):
        text = SCRIPT.read_text()
        catalogue = text.split('DEFAULT_APPS=(', 1)[1].split('\n)', 1)[0]
        package_rows = re.findall(r'^    (?:# )?"([a-z0-9@+_.-]+)"', catalogue, re.M)
        all_packages = set(package_rows)
        self.assertEqual(len(package_rows), len(all_packages), 'Duplicate package entries')
        active = set(re.findall(r'^    "([a-z0-9@+_.-]+)"', catalogue, re.M))
        for source in CATALOGUES.values():
            self.assertFalse(set(source['base']) - all_packages)
            self.assertFalse(set(source['drop']) - active)
            for platform, packages in source.get('platform_additions', {}).items():
                with self.subTest(platform=platform, revision=source['sha']):
                    self.assertFalse(set(packages) - all_packages)
                    self.assertFalse((set(packages) - set(source['base'])) & active,
                                     'Platform additions must remain opt-in')
            self.assertFalse(set(source.get('x86_64_only', [])) - all_packages)
            for cli in source['clis']:
                with self.subTest(cli=cli):
                    self.install_mise(cli['package'], cli['command'])
                    self.run_bash('is_npm_cli_installed ' + cli['command'])
            offered = set(self.run_bash('get_installed_npm_clis').splitlines())
            self.assertFalse({cli['command'] for cli in source['clis']} - offered)
        self.assertTrue({'ghostty', 'alacritty', 'opencode', '1password-beta', 'ufw-docker'} <= active)

    def test_v404_cli_selection_removes_only_selected_wrapper(self):
        self.packaged.unlink()
        bindings = 'o.bind("SUPER + M", "My Muse", { launch = "muse" })\n'
        self.bindings.write_text(bindings)
        sentinels = [self.home / path for path in
                     ('.local/share/mise/installs/tool/data', '.cache/muse/data', '.config/Cursor/settings')]
        for path in sentinels:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('keep')
        for selected, kept in [('cursor-agent', 'muse'), ('muse', 'cursor-agent')]:
            with self.subTest(selected=selected):
                stubs = {cmd: self.install_mise(V404_CLI_PACKAGES[cmd], cmd)
                         for cmd in (selected, kept)}
                kept_bytes = stubs[kept].read_bytes()
                self.assertEqual(set(self.run_bash('get_installed_npm_clis').splitlines()), set(stubs))
                output = self.run_bash('main', FILTER_SELECTION='⬢ ' + selected, CONFIRM_RESULT='0')
                self.assertIn('Completed all 1 selected removal(s).', output)
                self.assertFalse(stubs[selected].exists())
                self.assertEqual(stubs[kept].read_bytes(), kept_bytes)
                self.assertEqual(self.bindings.read_text(), bindings)
                self.assertFalse(list(self.bindings.parent.glob('*.backup.*')))
                self.assertTrue(all(path.read_text() == 'keep' for path in sentinels))
        self.assertFalse(self.calls('sudo'))
        self.assertTrue(all(call[1] == '-Qi' for call in self.calls('pacman')))

    def test_v404_cli_cancellation_keeps_wrappers(self):
        self.packaged.unlink()
        originals = {}
        for cmd in ('cursor-agent', 'muse'):
            stub = self.install_mise(V404_CLI_PACKAGES[cmd], cmd)
            originals[stub] = stub.read_bytes()
        self.run_bash('main', FILTER_SELECTION='⬢ cursor-agent\n⬢ muse', CONFIRM_RESULT='1')
        for stub, content in originals.items():
            self.assertEqual(stub.read_bytes(), content)
        self.assertFalse(self.calls('sudo'))
        self.assertTrue(all(call[1] == '-Qi' for call in self.calls('pacman')))

    def test_v404_modified_wrappers_are_not_offered_or_removed(self):
        for cmd in ('cursor-agent', 'muse'):
            stub = self.install_mise(V404_CLI_PACKAGES[cmd], cmd)
            original = stub.read_text()
            self.assertIn(cmd, self.run_bash('get_installed_npm_clis').splitlines())
            variants = {
                'custom command': original + '\necho customized\n',
                'different package': original.replace(V404_CLI_PACKAGES[cmd], 'other-package'),
                'different binary': original.replace('-- "' + cmd + '"', '-- "other-command"'),
            }
            if cmd == 'muse':
                variants['different URL'] = original.replace('api.meta.ai', 'example.invalid')
            for label, content in variants.items():
                with self.subTest(command=cmd, variant=label):
                    stub.write_text(content)
                    self.assertNotIn(cmd, self.run_bash('get_installed_npm_clis').splitlines())
                    self.run_bash('remove_npm_clis ' + cmd, expected=1)
                    self.assertEqual(stub.read_text(), content)
            stub.unlink()
            self.assertNotIn(cmd, self.run_bash('get_installed_npm_clis').splitlines())
            self.run_bash('remove_npm_clis ' + cmd, expected=1)

    def test_v404_symlinks_are_not_offered_or_removed(self):
        for cmd in ('cursor-agent', 'muse'):
            with self.subTest(command=cmd):
                stub = self.install_mise(V404_CLI_PACKAGES[cmd], cmd)
                original = stub.read_bytes()
                target = self.home / (cmd + '-user-managed')
                stub.rename(target)
                stub.symlink_to(target)
                self.assertNotIn(cmd, self.run_bash('get_installed_npm_clis').splitlines())
                self.run_bash('remove_npm_clis ' + cmd, expected=1)
                self.assertTrue(stub.is_symlink())
                self.assertEqual(target.read_bytes(), original)
                target.unlink()
                self.assertNotIn(cmd, self.run_bash('get_installed_npm_clis').splitlines())
                self.run_bash('remove_npm_clis ' + cmd, expected=1)
                self.assertTrue(stub.is_symlink())

    def test_v404_cli_deletion_failure_is_reported(self):
        stubs = {cmd: self.install_mise(V404_CLI_PACKAGES[cmd], cmd)
                 for cmd in ('cursor-agent', 'muse')}
        rm = self.bin / 'rm'
        rm.write_text('#!/bin/bash\nexit 1\n')
        rm.chmod(0o755)
        for cmd, stub in stubs.items():
            with self.subTest(command=cmd):
                original = stub.read_bytes()
                output = self.run_bash('remove_items --webapps-- --npmclis-- ' + cmd, expected=2)
                self.assertIn('Could not complete any selected removals.', output)
                self.assertEqual(stub.read_bytes(), original)
        self.assertFalse(self.calls('sudo'))
        self.assertFalse(self.calls('pacman'))

    def test_all_default_desktop_launchers_detected(self):
        for name in CATALOGUES['quattro']['desktops']:
            self.desktop(name, CATALOGUES['quattro']['desktops'][name])
        output = self.run_bash('get_installed_webapps').splitlines()
        self.assertTrue(set(CATALOGUES['quattro']['desktops']) <= set(output))

    def test_current_upstream_cli_discovery_and_preservation(self):
        current = CATALOGUES['quattro-10f1cbf']
        for cli in current['clis']:
            self.install_mise(cli['package'], cli['command'])
        missing = {cli['command'] for cli in current['clis']} - set(self.run_bash('get_installed_npm_clis').splitlines())
        self.assertFalse(missing)
        for cmd in ('basecamp', 'cf', 'grok'):
            with self.subTest(command=cmd):
                stub = self.home / '.local/bin' / cmd
                original = stub.read_bytes()
                stub.write_bytes(original + b'\necho custom\n')
                self.run_bash('remove_npm_clis ' + cmd, expected=1)
                self.assertNotIn(cmd, self.run_bash('get_installed_npm_clis').splitlines())
                self.assertEqual(stub.read_bytes(), original + b'\necho custom\n')
                stub.write_bytes(original)
                self.run_bash('remove_npm_clis ' + cmd)
                self.assertFalse(stub.exists())
        self.assertFalse(self.calls('sudo'))

    def test_basecamp_cli_and_webapp_are_independent(self):
        cli = next(cli for cli in CATALOGUES['quattro-10f1cbf']['clis'] if cli['command'] == 'basecamp')
        stub = self.install_mise(cli['package'], cli['command'])
        desktop = self.desktop('Basecamp', CATALOGUES['quattro-10f1cbf']['desktops']['Basecamp'])
        desktop_bytes = desktop.read_bytes()
        output = self.run_bash('enhanced_select_packages --webapps-- Basecamp --npmclis-- basecamp; '
                               'printf "RESULT<%s>|<%s>\\n" "$SELECTED_WEBAPPS" "$SELECTED_NPMCLIS"',
                               FILTER_SELECTION='🌐 Basecamp\n⬢ basecamp')
        self.assertIn('RESULT<Basecamp>|<basecamp>', output)
        self.run_bash('remove_items --webapps-- --npmclis-- basecamp')
        self.assertFalse(stub.exists())
        self.assertEqual(desktop.read_bytes(), desktop_bytes)
        self.install_mise(cli['package'], cli['command'])
        stub_bytes = stub.read_bytes()
        self.run_bash('remove_items --webapps-- Basecamp --npmclis--')
        self.assertFalse(desktop.exists())
        self.assertEqual(stub.read_bytes(), stub_bytes)
        self.assertFalse(self.calls('sudo'))

    def test_current_native_desktop_overrides_are_preserved(self):
        # 4.0.6 adds omarchy-browser.desktop, a NoDisplay link handler copied
        # into ~/.local/share/applications next to the webapps.
        for snapshot, current in CATALOGUES.items():
            if 'native_desktops' not in current:
                continue
            for name, content in current['desktops'].items():
                self.desktop(name, content)
            native = {name: self.desktop(name, content) for name, content in current['native_desktops'].items()}
            offered = set(self.run_bash('get_installed_webapps').splitlines())
            self.assertTrue(set(current['desktops']) <= offered)
            self.assertFalse(set(native) & offered)
            for name, path in native.items():
                with self.subTest(snapshot=snapshot, name=name):
                    self.run_bash('remove_webapps "$NAME"', expected=1, NAME=name)
                    self.assertEqual(path.read_text(), current['native_desktops'][name])
        self.assertIn('omarchy-browser', CATALOGUES['v4.0.6']['native_desktops'])
        self.assertFalse(self.calls('omarchy-webapp-remove'))

    def test_current_packaged_shortcuts_preserve_personal_overrides(self):
        shutil.copyfile(FIXTURES / 'applications-10f1cbf.lua', self.packaged)
        for item, key in [('omawrite', 'SUPER + SHIFT + W'), ('Google Messages', 'SUPER + SHIFT + CTRL + G')]:
            with self.subTest(item=item):
                self.assertIn(key, self.run_bash('find_packaged_unbind_keys "' + item + '"'))
        for item in ('monologue', 'hype'):
            self.assertEqual(self.run_bash('find_packaged_unbind_keys ' + item), '')
        original = 'o.bind("SUPER + SHIFT + W", "My editor", { launch = "nvim" })\n'
        self.bindings.write_text(original)
        self.run_bash('cleanup_bindings omawrite')
        updated = self.bindings.read_text()
        self.assertIn(original, updated)
        self.assertLess(updated.index('hl.unbind('), updated.index('o.bind('))
        marker = self.home / '.local/state/omarchy/preinstalls-removed'
        marker.parent.mkdir(parents=True)
        marker.touch()
        self.assertEqual(self.run_bash('find_packaged_unbind_keys "Google Messages"'), '')

    def test_hermes_without_ownership_contract_is_kept(self):
        stub = self.home / '.local/bin/hermes'
        original = '#!/bin/bash\n# Written by omarchy-install-hermes-cli.\n'
        stub.write_text(original)
        helper = self.bin / 'omarchy-install-hermes-cli'
        helper.write_text('#!/bin/bash\nprintf "%s\\n" "$*" > "$CALL_LOG.owns"\nexit 1\n')
        self.assertNotIn('hermes', self.run_bash('get_installed_npm_clis').splitlines())
        self.run_bash('remove_npm_clis hermes', expected=1)
        self.assertEqual(Path(str(self.log) + '.owns').read_text(), '--owns\n')
        self.assertEqual(stub.read_text(), original)
        self.assertFalse(self.calls('sudo'))

    def test_quattro_400_wrappers_and_docker_binding(self):
        subprocess.run(['bash', str(FIXTURES / 'mise-install-4.0.0.sh'), 'codex'],
                       env=self.env, check=True)
        self.run_bash('is_npm_cli_installed codex')
        shutil.copyfile(FIXTURES / 'applications-4.0.0.lua', self.packaged)
        self.assertIn('SUPER + SHIFT + D', self.run_bash('find_packaged_unbind_keys docker'))

    def test_legacy_npx_wrappers_detected(self):
        for package, command in [('@openai/codex', 'codex'), ('playwright', 'playwright-cli'),
                                 ('@mariozechner/pi-coding-agent', 'pi')]:
            subprocess.run(['bash', str(FIXTURES / 'npx-install.sh'), package, command],
                           env=self.env, check=True)
            self.run_bash('is_npm_cli_installed ' + command)

    def test_pnpm_runner_wrappers_and_personal_pnpm_commands(self):
        installer = FIXTURES / 'legacy/npm-install-bbdf873.sh'
        for args in [('@openai/codex', 'codex'), ('hunkdiff', 'hunk'),
                     ('playwright', 'playwright-cli', 'playwright')]:
            subprocess.run(['bash', str(installer), *args], env=self.env, check=True)
            self.run_bash('remove_npm_clis "$CMD"', CMD=args[1])
        wrapper = self.home / '.local/bin/codex'
        wrapper.write_text('#!/bin/bash\npnpm dlx @openai/codex "$@"\n')
        self.run_bash('remove_npm_clis codex', expected=1)
        self.assertTrue(wrapper.exists())

    def test_legacy_npx_templates_require_the_original_npm_package(self):
        wrapper = self.home / '.local/bin/codex'
        for launcher in ('npx --yes', 'mise exec node@latest -- npx --yes'):
            wrapper.write_text(f'#!/bin/bash\nexec {launcher} codex "$@"\n')
            self.run_bash('remove_npm_clis codex', expected=1)
            self.assertTrue(wrapper.exists())

    def test_custom_scripts_and_symlinks_are_kept(self):
        path = self.home / '.local/bin/gh'
        for content in ['#!/bin/bash\n# mise is optional\nexec /usr/bin/gh "$@"\n',
                        '#!/bin/bash\nexec mise exec gh -- gh "$@"\n',
                        '#!/bin/bash\n# pnpm dlx gh\nexec /usr/bin/gh "$@"\n']:
            path.write_text(content)
            self.run_bash('is_npm_cli_installed gh', expected=1)
        owned = self.install_mise()
        path.unlink()
        path.symlink_to(owned)
        self.run_bash('is_npm_cli_installed gh', expected=1)
        self.run_bash('is_npm_cli_installed ../codex', expected=1)

    def test_modified_wrapper_rechecked_before_removal(self):
        stub = self.install_mise()
        original = stub.read_text() + '\necho custom behaviour\n'
        stub.write_text(original)
        self.run_bash('remove_npm_clis codex', expected=1)
        self.assertEqual(stub.read_text(), original)

    def test_cli_deletion_handles_apostrophe_in_home(self):
        stub = self.install_mise()
        self.run_bash('remove_npm_clis codex')
        self.assertFalse(stub.exists())
        self.assertFalse(self.calls('sudo'))

    def test_hermes_ownership_contract(self):
        stub = self.home / '.local/bin/hermes'
        stub.write_text('#!/bin/bash\n# Written by omarchy-install-hermes-cli.\n')
        self.run_bash('remove_npm_clis hermes')
        self.assertFalse(stub.exists())
        self.assertTrue(all(call[1:] == ['--owns'] for call in self.calls('omarchy-install-hermes-cli')))
        stub.write_text('#!/bin/bash\n# My Hermes\n')
        self.run_bash('remove_npm_clis hermes', expected=1)
        self.assertTrue(stub.exists())

    def test_real_packaged_shortcuts(self):
        for item, key in [('obsidian', 'SUPER + SHIFT + O'), ('docker', 'SUPER + SHIFT + D'),
                          ('Google Messages', 'SUPER + SHIFT + CTRL + G'), ('Grok', 'SUPER + SHIFT + ALT + A')]:
            output = self.run_bash('find_packaged_unbind_keys "' + item + '"')
            self.assertIn(key, output)
        self.assertEqual(self.run_bash('find_packaged_unbind_keys omacalc'), '')

    def test_user_override_survives_and_backup_is_exact(self):
        original = 'o.bind("SUPER + SHIFT + O", "Editor", { launch = "nvim" })\n-- tail'
        self.bindings.write_text(original)
        self.bindings.chmod(0o640)
        upstream = self.packaged.read_bytes()
        self.run_bash('cleanup_bindings obsidian')
        updated = self.bindings.read_text()
        self.assertLess(updated.index('hl.unbind('), updated.index('o.bind('))
        self.assertIn(original, updated)
        self.assertEqual(self.bindings.stat().st_mode & 0o777, 0o640)
        backups = list(self.bindings.parent.glob('*.backup.*'))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(), original)
        self.assertEqual(self.packaged.read_bytes(), upstream)
        if shutil.which('luajit'):
            lua = self.root / 'check.lua'
            lua.write_text('local active = {}\n'
                           'o = { bind = function(k, label, v) active[k] = label end }\n'
                           'hl = { unbind = function(k) active[k] = nil end }\n'
                           'o.bind("SUPER + SHIFT + O", "Obsidian", {})\n'
                           'dofile(arg[1])\nassert(active["SUPER + SHIFT + O"] == "Editor")\n')
            subprocess.run(['luajit', str(lua), str(self.bindings)], check=True)

    def test_comments_do_not_count_as_unbinds_and_rerun_is_idempotent(self):
        self.bindings.write_text('-- hl.unbind("SUPER + SHIFT + A")\n')
        self.run_bash('cleanup_bindings ChatGPT ChatGPT')
        text = self.bindings.read_text()
        self.assertEqual(text.count('\nhl.unbind("SUPER + SHIFT + A")'), 1)
        self.run_bash('cleanup_bindings ChatGPT')
        self.assertEqual(self.bindings.read_text(), text)
        self.assertEqual(len(list(self.bindings.parent.glob('*.backup.*'))), 1)

    def test_active_unbind_ignores_whitespace(self):
        self.bindings.write_text("hl.unbind ( 'SUPER+SHIFT+A' ) -- mine\n")
        self.assertEqual(self.run_bash('find_packaged_unbind_keys ChatGPT'), '')

    def test_identical_lines_in_long_strings_are_preserved(self):
        binding = 'o.bind("SUPER + SHIFT + O", "Obsidian", { launch = "obsidian" })'
        literal = 'local text = [=[\n]]\n' + binding + '\n]=]\n'
        self.bindings.write_text(literal + binding + '\n')
        self.run_bash('cleanup_bindings obsidian')
        self.assertIn(literal, self.bindings.read_text())
        self.assertEqual(self.bindings.read_text().count(binding), 1)

    def test_ambiguous_long_string_layouts_are_preserved(self):
        binding = 'o.bind("SUPER + SHIFT + O", "Obsidian", { launch = "obsidian" })'
        for opener in ['local closing_example = "]]"; local documentation = [[',
                       'local first = [[example]]; local second = [[']:
            with self.subTest(opener=opener):
                original = opener + '\n' + binding + '\n]]\n'
                self.bindings.write_text(original)
                self.assertEqual(self.run_bash('find_app_bindings obsidian'), '')
                self.run_bash('cleanup_bindings obsidian')
                self.assertIn(original, self.bindings.read_text())

    def test_quoted_long_opener_cannot_expose_string_contents(self):
        original = ('local quoted = "[["\nlocal text = [=[\n]]\n'
                    'o.bind("K", "Obsidian", { launch = "obsidian" })\n]=]\n')
        self.bindings.write_text(original)
        self.assertEqual(self.run_bash('find_app_bindings obsidian'), '')
        self.run_bash('cleanup_bindings obsidian')
        self.assertIn(original, self.bindings.read_text())

    def test_long_string_unbind_example_is_not_active(self):
        self.bindings.write_text('local text = [=[\n]]\nhl.unbind("SUPER + SHIFT + A")\n]=]\n')
        self.assertIn('SUPER + SHIFT + A', self.run_bash('find_packaged_unbind_keys ChatGPT'))

    def test_legacy_focus_keeps_a_personal_launch_command(self):
        self.bindings.unlink()
        legacy = self.bindings.with_suffix('.conf')
        prefix = 'bindd = SUPER SHIFT, O, Notes, exec, omarchy-launch-or-focus "^obsidian$" '
        original = prefix + '"uwsm-app -- my-notes"\n'
        legacy.write_text(original + prefix + '"uwsm-app -- obsidian"\n')
        self.run_bash('cleanup_bindings obsidian')
        self.assertEqual(legacy.read_text(), original)

    def test_domain_matching_rejects_misleading_urls(self):
        for url in ['https://x.com.evil.example', 'https://xXcom',
                    'https://other.example/?next=https://x.com',
                    'https://x.com:password@other.example']:
            self.bindings.write_text(f'o.bind("K", "Site", {{ webapp = "{url}" }})\n')
            self.assertEqual(self.run_bash('find_app_bindings X'), '', url)
        self.bindings.write_text('o.bind("K", "Site", { webapp = "https://x.com:443/path" })\n')
        self.assertIn('o.bind', self.run_bash('find_app_bindings X'))

    def test_quoted_legacy_focus_webapp_requires_one_literal_url(self):
        self.bindings.unlink()
        legacy = self.bindings.with_suffix('.conf')
        valid = ('bindd = SUPER SHIFT CTRL, G, Google Messages, exec, '
                 'omarchy-launch-or-focus-webapp "Google Messages" "https://messages.google.com/"\n')
        other = (valid.replace('https://messages.google.com/', 'https://example.org/?next=https://messages.google.com/') +
                 valid.rstrip() + ' && notify-send "personal"\n' +
                 valid.replace('"https://messages.google.com/"', 'https://messages.google.com/;personal-command'))
        legacy.write_text(valid + other)
        self.assertEqual(self.run_bash('find_app_bindings "Google Messages"'), valid)
        self.run_bash('cleanup_bindings "Google Messages"')
        self.assertEqual(legacy.read_text(), other)

    def test_compound_or_multiline_lua_is_left_alone(self):
        text = ('o.bind("K", "App", { launch = "obsidian" }); do_something()\n'
                'o.bind("J", "App", {\n launch = "obsidian"\n})\n')
        self.bindings.write_text(text)
        self.assertEqual(self.run_bash('find_app_bindings obsidian'), '')

    def test_computed_and_overridden_lua_commands_are_preserved(self):
        self.packaged.unlink()
        tables = [
            'launch = "obsidian" .. "-custom"',
            'launch = "obsidian" .. suffix',
            'launch = "obsidian", launch = "nvim"',
            'launch = "obsidian", ["launch"] = "nvim"',
            'launch = "obsidian", tui = "nvim"',
            'launch = "obsidian", focus = compute_focus()',
            'launch = "obsidian", focus = "window" .. suffix',
            'launch = "obsidian", custom = do_something()',
            r'launch = "obsidian\\x2dcustom"',
        ]
        original = ''.join('o.bind("K", "Personal", { ' + table + ' })\n' for table in tables)
        self.bindings.write_text(original)
        self.assertEqual(self.run_bash('find_app_bindings obsidian'), '')
        self.run_bash('cleanup_bindings obsidian')
        self.assertEqual(self.bindings.read_text(), original)
        self.assertFalse(list(self.bindings.parent.glob('*.backup.*')))

    def test_computed_webapp_url_is_preserved(self):
        self.packaged.unlink()
        original = 'o.bind("K", "Personal", { webapp = "https://x.com" .. ".example.org" })\n'
        self.bindings.write_text(original)
        self.assertEqual(self.run_bash('find_app_bindings X'), '')
        self.run_bash('cleanup_bindings X')
        self.assertEqual(self.bindings.read_text(), original)

    def test_literal_lua_focus_fields_and_quotes_are_supported(self):
        self.packaged.unlink()
        original = ('o.bind("K", "Bob\'s notes", { launch = "obsidian", focus = "^obsidian$", })\n'
                    "o.bind('J', nil, { launch = 'obsidian', focus = true })\n"
                    "o.bind('L', 'Notes', { launch = 'obsidian', }) -- keep matching literal bindings\n")
        self.bindings.write_text(original)
        self.assertEqual(self.run_bash('find_app_bindings obsidian'), original)
        self.run_bash('cleanup_bindings obsidian')
        self.assertEqual(self.bindings.read_text(), '')

    def test_legacy_conf_cleanup_and_final_line(self):
        self.bindings.unlink()
        legacy = self.bindings.with_suffix('.conf')
        legacy.write_text('bindd = SUPER, O, App, exec, uwsm-app -- obsidian\n# keep final')
        self.run_bash('cleanup_bindings obsidian')
        self.assertEqual(legacy.read_text(), '# keep final\n')
        self.assertFalse(self.bindings.exists())

    def test_missing_lua_created_for_quattro(self):
        self.bindings.unlink()
        (self.bindings.parent / 'hyprland.lua').write_text('require("default.hypr.omarchy")\n')
        self.run_bash('cleanup_bindings ChatGPT')
        self.assertIn('hl.unbind("SUPER + SHIFT + A")', self.bindings.read_text())

    def test_global_flags_and_marker_disable_packaged_shortcuts(self):
        config = self.bindings.parent / 'hyprland.lua'
        for flag in ['omarchy_default_bindings', 'omarchy_preinstalled_bindings']:
            config.write_text(flag + ' = false\n')
            self.assertEqual(self.run_bash('find_packaged_unbind_keys ChatGPT'), '')
        config.write_text('-- omarchy_preinstalled_bindings = false\n')
        marker = self.home / '.local/state/omarchy/preinstalls-removed'
        marker.parent.mkdir(parents=True)
        marker.touch()
        self.assertEqual(self.run_bash('find_packaged_unbind_keys ChatGPT'), '')
        config.write_text('omarchy_preinstalled_bindings = true\n')
        self.assertIn('SUPER + SHIFT + A', self.run_bash('find_packaged_unbind_keys ChatGPT'))

    def test_backup_and_replace_failures_keep_original(self):
        original = '-- personal config\n'
        self.bindings.write_text(original)
        for command in ['cp', 'mktemp', 'mv']:
            with self.subTest(command=command):
                self.run_bash(command + '() { return 1; }; cleanup_bindings ChatGPT', expected=1)
                self.assertEqual(self.bindings.read_text(), original)

    def test_config_changed_during_cleanup_is_not_overwritten(self):
        self.run_bash('cp() { command cp "$@"; echo "-- concurrent edit" >> "$BINDINGS_FILE"; }; cleanup_bindings ChatGPT', expected=1)
        self.assertEqual(self.bindings.read_text(), '-- concurrent edit\n')

    def test_symlink_to_packaged_config_is_refused(self):
        original = self.packaged.read_bytes()
        self.bindings.unlink()
        self.bindings.symlink_to(self.packaged)
        self.run_bash('cleanup_bindings ChatGPT', expected=1)
        self.assertEqual(self.packaged.read_bytes(), original)
        self.assertTrue(self.bindings.is_symlink())

    def test_symlink_into_older_home_checkout_is_refused_after_upgrade(self):
        target = self.home / '.local/share/omarchy/default/hypr/bindings.conf'
        target.parent.mkdir(parents=True)
        original = 'bindd = SUPER, O, App, exec, uwsm-app -- obsidian\n'
        target.write_text(original)
        self.bindings.unlink()
        legacy = self.bindings.with_suffix('.conf')
        legacy.symlink_to(target)
        self.run_bash('cleanup_bindings obsidian', expected=1)
        self.assertEqual(target.read_text(), original)
        self.assertTrue(legacy.is_symlink())
        self.assertFalse(list(target.parent.glob('*.backup.*')))

    def test_symlink_to_personal_dotfile_is_preserved(self):
        target = self.home / 'dotfiles/bindings.lua'
        target.parent.mkdir()
        target.write_text('-- my config\n')
        self.bindings.unlink()
        self.bindings.symlink_to(target)
        self.run_bash('cleanup_bindings ChatGPT')
        self.assertTrue(self.bindings.is_symlink())
        self.assertIn('hl.unbind', target.read_text())

    def test_packages_are_one_transaction(self):
        self.run_bash('remove_packages docker docker-buildx docker-compose')
        self.assertEqual([call for call in self.calls('pacman') if call[1] == '-Rns'],
                         [['pacman', '-Rns', '--noconfirm', '--', 'docker', 'docker-buildx', 'docker-compose']])

    def test_sudo_failure_counts_every_package(self):
        output = self.run_bash('REMOVE_BINDINGS=true; remove_items obsidian omawrite', expected=2, SUDO_RESULT='1')
        self.assertIn('❌ FAILED', output)
        self.assertEqual(self.bindings.read_text(), '')
        self.assertFalse([call for call in self.calls('pacman') if call[1] == '-Rns'])

    def test_package_failure_keeps_shortcuts(self):
        original = 'o.bind("K", "Obsidian", { launch = "obsidian" })\n'
        self.bindings.write_text(original)
        self.run_bash('REMOVE_BINDINGS=true; remove_items obsidian', expected=2, PACMAN_RESULT='1')
        self.assertEqual(self.bindings.read_text(), original)
        self.assertFalse(list(self.bindings.parent.glob('*.backup.*')))

    def test_partial_removal_only_cleans_successful_items(self):
        path = self.desktop('Google Photos')
        output = self.run_bash('REMOVE_BINDINGS=true; remove_items obsidian --webapps-- "Google Photos"',
                               expected=1, PACMAN_RESULT='1')
        self.assertFalse(path.exists())
        self.assertIn('PARTIAL SUCCESS', output)
        self.assertIn('SUPER + SHIFT + P', self.bindings.read_text())
        self.assertNotIn('SUPER + SHIFT + O', self.bindings.read_text())

    def test_blocked_package_is_kept_and_the_rest_removed(self):
        self.packaged.unlink()
        output = self.run_bash('main', expected=1, INSTALLED_PACKAGES='docker obsidian',
                               STUB_REQUIRED_BY=json.dumps({'docker': ['ufw-docker']}),
                               FILTER_SELECTION='📦 docker\n📦 obsidian', CONFIRM_RESULT='0')
        removals = [call for call in self.calls('pacman') if call[1] == '-Rns']
        self.assertEqual(removals, [['pacman', '-Rns', '--noconfirm', '--', 'obsidian']])
        self.assertIn('docker (required by ufw-docker)', output)
        self.assertIn('Ready to remove 1 item(s)', output)
        self.assertIn('PARTIAL SUCCESS', output)
        self.assertIn('Completed 1 of 2 selected removal(s).', output)
        self.assertIn('Not removed (required by other packages): docker', output)
        self.assertFalse([call for call in self.calls('sudo') if '--print' in call], 'dry run needs no root')
        self.assertEqual(Path(str(self.log) + '.dry-run-locale').read_text(), 'C\nC\nC\n')

    def test_packages_needed_by_kept_packages_are_kept_too(self):
        output = self.run_bash(
            'find_blocked_packages docker containerd obsidian; printf "<%s>|<%s>|<%s>|<%s>\\n" '
            '"${REMOVABLE_PACKAGES[*]}" "${KEPT_PACKAGES[*]}" "${KEPT_REASONS[docker]}" "${KEPT_REASONS[containerd]}"',
            STUB_REQUIRED_BY=json.dumps({'docker': ['ufw-docker', 'once-bin'], 'containerd': ['docker']}))
        self.assertIn('<obsidian>|<docker containerd>|<ufw-docker, once-bin>|<docker>', output)
        self.assertFalse(self.calls('sudo'))

    def check_docker_plugin_partial_removal(self, legacy=False):
        if legacy:
            self.bindings.unlink()
            self.bindings = self.bindings.with_suffix('.conf')
        for plugin, command in [('docker-compose', 'docker compose'),
                                ('docker-buildx', 'docker buildx')]:
            with self.subTest(plugin=plugin, legacy=legacy):
                if legacy:
                    docker = 'bindd = SUPER SHIFT, D, Docker, exec, omarchy-launch-tui lazydocker\n'
                    plugin_binding = f'bindd = SUPER, P, Plugin, exec, omarchy-launch-tui {command} version\n'
                    obsidian = 'bindd = SUPER SHIFT, O, Notes, exec, uwsm-app -- obsidian\n'
                else:
                    docker = 'o.bind("SUPER + SHIFT + D", "Docker", { tui = "omarchy-launch-docker-tui" })\n'
                    plugin_binding = f'o.bind("SUPER + P", "Plugin", {{ tui = "{command} version" }})\n'
                    obsidian = 'o.bind("SUPER + SHIFT + O", "Notes", { launch = "obsidian" })\n'
                original = docker + plugin_binding + obsidian
                self.bindings.write_text(original)
                self.log.unlink(missing_ok=True)
                previous_backups = set(self.bindings.parent.glob('*.backup.*'))
                output = self.run_bash(
                    'main', expected=1, INSTALLED_PACKAGES=f'docker {plugin} obsidian',
                    STUB_REQUIRED_BY=json.dumps({'docker': ['ufw-docker']}),
                    FILTER_SELECTION=f'📦 docker ⌨\n📦 {plugin} ⌨\n📦 obsidian ⌨',
                    CONFIRM_RESULT='0')
                removals = [call for call in self.calls('pacman') if call[1] == '-Rns']
                self.assertEqual(removals, [['pacman', '-Rns', '--noconfirm', '--', plugin, 'obsidian']])
                result = self.bindings.read_text()
                self.assertIn(docker, result)
                self.assertNotIn(plugin_binding, result)
                self.assertNotIn(obsidian, result)
                self.assertNotIn('hl.unbind("SUPER + SHIFT + D")', result)
                if not legacy:
                    self.assertIn('hl.unbind("SUPER + SHIFT + O")', result)
                backups = set(self.bindings.parent.glob('*.backup.*')) - previous_backups
                self.assertEqual(len(backups), 1)
                self.assertEqual(backups.pop().read_text(), original)
                self.assertIn('Not removed (required by other packages): docker', output)
                self.assertIn('Completed 2 of 3 selected removal(s).', output)

    def test_docker_plugins_preserve_kept_docker_shortcuts(self):
        self.check_docker_plugin_partial_removal()

    def test_docker_plugins_preserve_kept_docker_legacy_shortcuts(self):
        self.check_docker_plugin_partial_removal(legacy=True)

    def test_plugin_command_matches_do_not_claim_other_docker_commands(self):
        commands = ['docker', 'docker ps', 'lazydocker', 'omarchy-launch-docker-tui',
                    'docker-compose up', 'docker compose up', 'docker compose-extra',
                    'docker-buildx version', 'docker buildx version', 'docker buildx-extra']
        for legacy in (False, True):
            with self.subTest(legacy=legacy):
                if legacy:
                    lines = [f'bindd = SUPER, {i}, Tool, exec, omarchy-launch-tui {cmd}'
                             for i, cmd in enumerate(commands)]
                else:
                    lines = [f'o.bind("SUPER + {i}", "Tool", {{ tui = "{cmd}" }})'
                             for i, cmd in enumerate(commands)]
                self.bindings.write_text('\n'.join(lines) + '\n')
                for package, indices in [('docker-compose', (4, 5)), ('docker-buildx', (7, 8)),
                                         ('lazydocker', (2, 3))]:
                    self.assertEqual(self.run_bash('find_app_bindings ' + package).splitlines(),
                                     [lines[i] for i in indices])

    def test_1password_cli_removal_preserves_gui_shortcuts(self):
        gui = 'o.bind("SUPER + SHIFT + SLASH", "Passwords", { omarchy = "1password" })\n'
        cli = 'o.bind("SUPER + P", "Vault CLI", { tui = "op item list" })\n'
        self.bindings.write_text(gui + cli)
        self.run_bash('REMOVE_BINDINGS=true; remove_items 1password-cli')
        self.assertEqual(self.bindings.read_text(), gui)
        self.assertEqual(next(self.bindings.parent.glob('*.backup.*')).read_text(), gui + cli)

    def test_docker_and_blocker_can_be_removed_together(self):
        output = self.run_bash(
            'main', INSTALLED_PACKAGES='docker ufw-docker',
            STUB_REQUIRED_BY=json.dumps({'docker': ['ufw-docker']}),
            FILTER_SELECTION='📦 docker ⌨\n📦 ufw-docker', CONFIRM_RESULT='0')
        removals = [call for call in self.calls('pacman') if call[1] == '-Rns']
        self.assertEqual(removals, [['pacman', '-Rns', '--noconfirm', '--', 'docker', 'ufw-docker']])
        self.assertIn('Completed all 2 selected removal(s).', output)
        self.assertIn('hl.unbind("SUPER + SHIFT + D")', self.bindings.read_text())

    def test_selected_docker_launcher_keeps_retained_engine_shortcuts(self):
        desktop = self.desktop('Docker')
        engine = 'o.bind("SUPER + E", "Containers", { tui = "docker ps" })\n'
        tui = 'o.bind("SUPER + SHIFT + D", "Docker", { tui = "omarchy-launch-docker-tui" })\n'
        self.bindings.write_text(engine + tui)
        output = self.run_bash(
            'main', expected=1, INSTALLED_PACKAGES='docker',
            STUB_REQUIRED_BY=json.dumps({'docker': ['ufw-docker']}),
            FILTER_SELECTION='📦 docker ⌨\n🌐 Docker ⌨', CONFIRM_RESULT='0')
        self.assertFalse(desktop.exists())
        self.assertEqual(self.calls('omarchy-tui-remove'), [['omarchy-tui-remove', 'Docker']])
        self.assertFalse([call for call in self.calls('pacman') if call[1] == '-Rns'])
        self.assertFalse(self.calls('sudo'))
        self.assertIn(engine, self.bindings.read_text())
        self.assertNotIn(tui, self.bindings.read_text())
        self.assertIn('hl.unbind("SUPER + SHIFT + D")', self.bindings.read_text())
        self.assertIn('Completed 1 of 2 selected removal(s).', output)

    def test_blocked_package_cancellation_and_sudo_failure_keep_shortcuts(self):
        original = 'o.bind("SUPER + SHIFT + O", "Notes", { launch = "obsidian" })\n'
        for confirm, sudo, status in [('1', '0', 0), ('0', '1', 2)]:
            with self.subTest(confirm=confirm, sudo=sudo):
                self.bindings.write_text(original)
                self.log.unlink(missing_ok=True)
                self.run_bash('main', expected=status, INSTALLED_PACKAGES='docker obsidian',
                              STUB_REQUIRED_BY=json.dumps({'docker': ['ufw-docker']}),
                              FILTER_SELECTION='📦 docker ⌨\n📦 obsidian ⌨',
                              CONFIRM_RESULT=confirm, SUDO_RESULT=sudo)
                self.assertFalse([call for call in self.calls('pacman') if call[1] == '-Rns'])
                self.assertEqual(self.bindings.read_text(), original)
                self.assertFalse(list(self.bindings.parent.glob('*.backup.*')))

    def test_unexpected_dependency_diagnostic_cannot_loop_forever(self):
        output = self.run_bash('find_blocked_packages obsidian; status=$?; '
                               'printf "<%s>|<%s>\\n" "${REMOVABLE_PACKAGES[*]}" "${KEPT_PACKAGES[*]}"; exit "$status"',
                               expected=1, timeout=3, STUB_DRY_RUN_ERROR="could not satisfy dependencies\n"
                               ":: removing unselected-dependency breaks dependency 'library' required by consumer")
        self.assertIn('<obsidian>|<>', output)
        self.assertEqual(len(self.calls('pacman')), 1)
        self.assertFalse(self.calls('sudo'))

    def test_only_blocked_packages_removes_nothing(self):
        self.packaged.unlink()
        output = self.run_bash('main', expected=1, INSTALLED_PACKAGES='docker',
                               STUB_REQUIRED_BY=json.dumps({'docker': ['ufw-docker']}),
                               FILTER_SELECTION='📦 docker', CONFIRM_RESULT='0')
        self.assertIn('docker (required by ufw-docker)', output)
        self.assertIn('Nothing was removed', output)
        self.assertNotIn('CONFIRMATION REQUIRED', output)
        self.assertFalse(self.calls('sudo'))
        self.assertFalse([call for call in self.calls('pacman') if call[1] == '-Rns'])

    def test_unexplained_dry_run_failure_aborts_before_confirmation(self):
        self.packaged.unlink()
        output = self.run_bash('main', expected=1, INSTALLED_PACKAGES='docker obsidian',
                               FILTER_SELECTION='📦 docker\n📦 obsidian', CONFIRM_RESULT='0',
                               STUB_DRY_RUN_ERROR='target not found: docker')
        self.assertIn('nothing was removed', output)
        self.assertNotIn('CONFIRMATION REQUIRED', output)
        self.assertFalse(self.calls('sudo'))
        self.assertFalse([call for call in self.calls('pacman') if call[1] == '-Rns'])

    def test_confirmation_includes_additional_dependencies(self):
        self.packaged.unlink()
        output = self.run_bash('main', INSTALLED_PACKAGES='obsidian electron',
                               FILTER_SELECTION='📦 obsidian', STUB_EXTRA_DEPENDENCIES='electron')
        self.assertIn('Additional dependencies to remove (1)', output)
        self.assertIn('• electron', output)
        self.assertLess(output.index('• electron'), output.index('Proceed with removal?'))
        self.assertFalse(self.calls('sudo'))

    def test_changed_package_plan_keeps_packages_and_shortcuts(self):
        original = 'o.bind("K", "Notes", { launch = "obsidian" })\n'
        self.bindings.write_text(original)
        output = self.run_bash('main', expected=2, INSTALLED_PACKAGES='obsidian',
                               FILTER_SELECTION='📦 obsidian ⌨', CONFIRM_RESULT='0',
                               STUB_PLAN_SEQUENCE=json.dumps([['obsidian'], ['obsidian', 'electron']]))
        self.assertIn('package removal plan changed', output)
        self.assertFalse(self.calls('sudo'))
        self.assertFalse([call for call in self.calls('pacman') if call[1] == '-Rns'])
        self.assertEqual(self.bindings.read_text(), original)

    def test_missing_target_in_preview_cannot_authorize_removal(self):
        self.run_bash('find_blocked_packages obsidian', expected=1, STUB_PLAN_OUTPUT='electron')
        self.run_bash('remove_packages obsidian', expected=1, STUB_PLAN_OUTPUT='electron')
        self.assertFalse(self.calls('sudo'))

    def test_preview_warnings_are_not_package_targets(self):
        output = self.run_bash('find_blocked_packages obsidian; '
                              'printf "PLAN<%s>" "${PLANNED_PACKAGES[*]}"',
                              STUB_PLAN_OUTPUT="warning: database file missing\nobsidian\nelectron")
        self.assertIn('PLAN<obsidian electron>', output)

    def test_shortcut_only_requires_consent(self):
        self.run_bash('remove_items --webapps-- ChatGPT', expected=2)
        self.assertEqual(self.bindings.read_text(), '')
        self.run_bash('REMOVE_BINDINGS=true; remove_items --webapps-- ChatGPT')
        self.assertIn('SUPER + SHIFT + A', self.bindings.read_text())
        self.assertFalse(self.calls('omarchy-webapp-remove'))

    def test_shortcut_cleanup_failure_is_not_success(self):
        output = self.run_bash('cp() { return 1; }; REMOVE_BINDINGS=true; remove_items --webapps-- ChatGPT', expected=2)
        self.assertIn('❌ FAILED', output)
        output = self.run_bash('cp() { return 1; }; REMOVE_BINDINGS=true; remove_items obsidian', expected=1)
        self.assertIn('PARTIAL SUCCESS', output)
        self.assertIn('cleanup could not be completed', output)

    def test_native_desktop_with_same_name_is_preserved(self):
        native = self.desktop('Google Photos', '[Desktop Entry]\nExec=my-photo-editor\n')
        self.run_bash('remove_webapps "Google Photos"', expected=1)
        self.assertTrue(native.exists())
        self.assertFalse(self.calls('omarchy-webapp-remove'))

    def test_tui_removal_is_selective(self):
        docker = self.desktop('Docker')
        usage = self.desktop('Disk Usage')
        self.run_bash('remove_webapps Docker')
        self.assertFalse(docker.exists())
        self.assertTrue(usage.exists())
        self.assertEqual(self.calls('omarchy-tui-remove'), [['omarchy-tui-remove', 'Docker']])
        self.assertFalse(self.calls('sudo'))

    def test_selection_preserves_names_and_categories(self):
        self.desktop('Google Photos')
        output = self.run_bash('enhanced_select_packages opencode --webapps-- "Google Photos" --npmclis-- opencode; '
                               'printf "RESULT<%s>|<%s>|<%s>\\n" "$SELECTED_PACKAGES" "$SELECTED_WEBAPPS" "$SELECTED_NPMCLIS"',
                               FILTER_SELECTION='🌐 Google Photos ⌨\n⬢ opencode')
        self.assertIn('RESULT<>|<Google Photos>|<opencode>', output)

    def filter_rows(self, code='enhanced_select_packages obsidian --webapps-- "Google Photos" --npmclis-- codex',
                    **environment):
        environment.setdefault('INSTALLED_PACKAGES', 'obsidian')
        self.run_bash(code, expected=1, FILTER_RESULT='1', **environment)
        return Path(str(self.log) + '.filter').read_text().splitlines()

    def test_every_curated_item_has_a_description(self):
        output = self.run_bash(
            'for name in "${DEFAULT_WEBAPPS[@]}" "${DEFAULT_TUIS[@]}"; do '
            'printf "webapp\\t%s\\t%s\\n" "$name" "$(curated_description_for webapp "$name")"; done; '
            'for name in "${DEFAULT_NPM_CLIS[@]}"; do '
            'printf "npmcli\\t%s\\t%s\\n" "$name" "$(curated_description_for npmcli "$name")"; done')
        rows = [line.split('\t') for line in output.splitlines()]
        self.assertGreaterEqual(len(rows), 40)
        for category, name, description in rows:
            with self.subTest(category=category, name=name):
                self.assertTrue(description)
                self.assertLessEqual(len(description), 100)
                self.assertEqual(description, ' '.join(description.split()))
                self.assertFalse(description.endswith('.'))
        self.assertNotEqual(self.run_bash('curated_description_for webapp Grok'),
                            self.run_bash('curated_description_for npmcli grok'))

    def test_descriptions_do_not_enter_name_search(self):
        rows = self.filter_rows('enhanced_select_packages docker docker-buildx',
                               INSTALLED_PACKAGES='docker docker-buildx',
                               STUB_PACKAGE_DESCRIPTIONS=json.dumps({'docker': 'Containers',
                                                                    'docker-buildx': 'Docker Docker Docker'}))
        self.assertEqual([row.split('\t')[0] for row in rows], ['📦 docker ⌨', '📦 docker-buildx'])
        self.assertEqual([row.split('\t')[1] for row in rows], ['📦 docker ⌨', '📦 docker-buildx'])
        self.assertEqual([row.split('\t')[3] for row in rows], ['Containers', 'Docker Docker Docker'])
        fzf_calls = [call for call in self.calls('fzf') if call[1:] != ['--version']]
        self.assertEqual(len(fzf_calls), 1)
        args = fzf_calls[0]
        self.assertIn('--nth=1', args)
        self.assertIn('--with-nth=1', args)
        self.assertTrue(any(arg.startswith('--preview=') and '{2}' in arg and '{4}' in arg for arg in args))
        self.assertTrue(any(arg.startswith('--bind=') and 'double-click:ignore' in arg and 'FZF_SELECT_COUNT' in arg for arg in args))

    def test_gum_fallback_keeps_descriptions_out_of_filter_rows(self):
        rows = self.filter_rows('enhanced_select_packages docker docker-buildx',
                               OMARCHY_CLEANER_SELECTOR='gum',
                               INSTALLED_PACKAGES='docker docker-buildx',
                               STUB_PACKAGE_DESCRIPTIONS=json.dumps({'docker': 'Containers',
                                                                    'docker-buildx': 'Docker Docker Docker'}))
        self.assertEqual(rows, ['📦 docker ⌨', '📦 docker-buildx'])
        self.assertFalse([call for call in self.calls('pacman') if '--' in call])

    def test_selector_ignores_inherited_preselection(self):
        self.filter_rows(OMARCHY_CLEANER_SELECTOR='gum', GUM_FILTER_SELECTED='*')
        self.assertEqual(Path(str(self.log) + '.filter-env').read_text(), '')

    def test_fzf_selector_clears_inherited_env_and_forces_bash(self):
        self.filter_rows(FZF_DEFAULT_OPTS='--preview "echo evil"',
                         FZF_DEFAULT_OPTS_FILE='/tmp/custom',
                         SHELL='/usr/bin/fish',
                         BASH_ENV='/tmp/evil-bash-env')
        env = json.loads(Path(str(self.log) + '.fzf-env').read_text())
        self.assertEqual(env['FZF_DEFAULT_OPTS'], '')
        self.assertEqual(env['FZF_DEFAULT_OPTS_FILE'], '')
        self.assertEqual(env['BASH_ENV'], '')
        self.assertTrue(env['SHELL'].endswith('/bash'), env['SHELL'])
        version_env = json.loads(Path(str(self.log) + '.fzf-version-env').read_text())
        self.assertEqual(version_env['FZF_DEFAULT_OPTS'], '')
        self.assertEqual(version_env['FZF_DEFAULT_OPTS_FILE'], '')

    def test_fzf_preview_wrap_matches_version(self):
        for version, expected_wrap in (('0.46.0 (stub)', ',wrap,'), ('0.68.0 (stub)', ',wrap-word,')):
            with self.subTest(version=version):
                self.log.unlink(missing_ok=True)
                self.filter_rows('enhanced_select_packages docker',
                                 INSTALLED_PACKAGES='docker',
                                 STUB_FZF_VERSION=version)
                fzf_calls = [call for call in self.calls('fzf') if call[1:] != ['--version']]
                self.assertEqual(len(fzf_calls), 1)
                preview_win = [arg for arg in fzf_calls[0] if arg.startswith('--preview-window=')]
                self.assertEqual(len(preview_win), 1)
                self.assertIn(expected_wrap, preview_win[0])

    def test_old_fzf_version_falls_back_to_gum(self):
        rows = self.filter_rows('enhanced_select_packages docker',
                               INSTALLED_PACKAGES='docker',
                               STUB_FZF_VERSION='0.44.1 (debian)')
        self.assertEqual(rows, ['📦 docker ⌨'])
        self.assertEqual([call for call in self.calls('fzf') if call[1:] != ['--version']], [])
        self.assertTrue(any(call[1] == 'filter' for call in self.calls('gum')))

    def test_fzf_runtime_error_warns_and_falls_back_to_gum(self):
        output = self.run_bash('enhanced_select_packages docker; printf "RESULT<%s>\\n" "$SELECTED_PACKAGES"',
                               INSTALLED_PACKAGES='docker',
                               FZF_RESULT='2',
                               FILTER_SELECTION='📦 docker ⌨')
        self.assertIn('fzf selector failed (exit 2); falling back to gum', output)
        self.assertIn('RESULT<docker>', output)
        self.assertTrue(any(call[1] == 'filter' for call in self.calls('gum')))

    def test_preview_title_strips_control_characters_and_tabs_fall_back_to_gum(self):
        rows = self.filter_rows('enhanced_select_packages --webapps-- "App\x1b[31mName"',
                               INSTALLED_PACKAGES='')
        self.assertEqual(rows[0].split('\t')[1], '🌐 App [31mName (shortcut only)')
        self.assertFalse(any(ord(c) < 32 for c in rows[0].split('\t')[1]))

        self.log.unlink(missing_ok=True)
        tab_output = self.run_bash('enhanced_select_packages --webapps-- "Bad\tName"; printf "RESULT<%s>\\n" "$SELECTED_WEBAPPS"',
                                   INSTALLED_PACKAGES='',
                                   FILTER_SELECTION='🌐 Bad\tName (shortcut only)')
        self.assertEqual([call for call in self.calls('fzf') if call[1:] != ['--version']], [])
        self.assertIn('RESULT<Bad\tName>', tab_output)

    def test_main_respects_gum_selector_override(self):
        self.packaged.unlink()
        output = self.run_bash('main', INSTALLED_PACKAGES='opencode', CONFIRM_RESULT='1',
                               OMARCHY_CLEANER_SELECTOR='gum',
                               FILTER_SELECTION='📦 opencode')
        self.assertEqual([call for call in self.calls('fzf') if call[1:] != ['--version']], [])
        self.assertTrue(any(call[1] == 'filter' for call in self.calls('gum')))
        self.assertIn('• opencode — Test package opencode', output)

    def test_confirmation_retains_full_unicode_descriptions(self):
        description = '基于本地纯文本文件夹的强大知识库，支持双向链接、图谱视图和丰富的社区插件生态系统'
        for columns in ('40', '80'):
            with self.subTest(columns=columns):
                output = self.run_bash('load_package_descriptions obsidian; print_confirmation_items package obsidian',
                                       INSTALLED_PACKAGES='obsidian', COLUMNS=columns,
                                       STUB_PACKAGE_DESCRIPTIONS=json.dumps({'obsidian': description}))
                self.assertIn('• obsidian — ' + description, output)
                self.assertIn('--width ' + columns, output)

    def test_missing_description_keeps_plain_confirmation(self):
        output = self.run_bash('load_package_descriptions obsidian; print_confirmation_items package obsidian',
                               INSTALLED_PACKAGES='obsidian',
                               STUB_PACKAGE_DESCRIPTIONS=json.dumps({'obsidian': 'None'}))
        self.assertIn('• obsidian\n', output)
        self.assertNotIn(' — ', output)

    def test_package_description_control_characters_are_removed(self):
        hostile = 'Notes\x1b]0;owned\x07 app\x1b[31m in\tred\r'
        output = self.run_bash('load_package_descriptions obsidian; print_confirmation_items package obsidian',
                               INSTALLED_PACKAGES='obsidian',
                               STUB_PACKAGE_DESCRIPTIONS=json.dumps({'obsidian': hostile}))
        self.assertIn('Notes ]0;owned app [31m in red', output)
        self.assertFalse(any(ord(char) < 32 and char != '\n' for char in output))

    def test_confirmation_lists_descriptions(self):
        self.packaged.unlink()
        self.install_mise()
        output = self.run_bash('main', INSTALLED_PACKAGES='opencode', CONFIRM_RESULT='1',
                               STUB_PACKAGE_DESCRIPTIONS=json.dumps({'opencode': 'The open source coding agent'}),
                               FILTER_SELECTION='📦 opencode\n⬢ codex')
        self.assertIn('• opencode — The open source coding agent\n', output)
        self.assertIn('• codex — OpenAI coding agent', output)
        self.assertFalse(self.calls('sudo'))
        self.assertTrue(all(call[1] == '-Qi' or call[1:3] == ['-Rs', '--print'] for call in self.calls('pacman')))
        self.assertTrue(self.home.joinpath('.local/bin/codex').exists())

    def test_package_descriptions_are_read_unwrapped_in_the_c_locale(self):
        self.run_bash('load_package_descriptions obsidian', INSTALLED_PACKAGES='obsidian')
        self.assertEqual(Path(str(self.log) + '.pacman-env').read_text(), 'LC_ALL=C COLUMNS=0\n')
        self.assertIn(['pacman', '-Qi', '--', 'obsidian'], self.calls('pacman'))

    def test_wrapped_package_descriptions_are_kept_whole(self):
        long = 'A powerful knowledge base that works on top of a local folder of plain text Markdown files'
        environment = {**self.env, 'COLUMNS': '80', 'INSTALLED_PACKAGES': 'obsidian',
                       'STUB_PACKAGE_DESCRIPTIONS': json.dumps({'obsidian': long})}
        stub = subprocess.run([str(self.bin / 'pacman'), '-Qi', '--', 'obsidian'], env=environment,
                              capture_output=True, text=True).stdout
        self.assertIn('\n' + ' ' * 18 + 'of plain text', stub)
        for forced_wrap in ('', '40'):
            with self.subTest(forced_wrap=forced_wrap):
                output = self.run_bash('load_package_descriptions obsidian; '
                                       'printf "<%s>" "${PACKAGE_DESCRIPTIONS[obsidian]}"',
                                       **{**environment, 'STUB_PACMAN_WRAP': forced_wrap})
                self.assertEqual(output, '<' + long + '>')

    def test_parse_sections_handles_empty_and_space_names(self):
        output = self.run_bash('parse_sections --webapps-- "Google Photos" --npmclis-- codex; '
                               'printf "RESULT<%s>|<%s>|<%s>\\n" "${#PARSED_PACKAGES[@]}" "${PARSED_WEBAPPS[0]}" "${PARSED_NPMCLIS[0]}"')
        self.assertIn('RESULT<0>|<Google Photos>|<codex>', output)

    def test_final_confirmation_cancellation_has_no_mutations(self):
        self.packaged.unlink()
        self.run_bash('main', INSTALLED_PACKAGES='opencode', FILTER_SELECTION='📦 opencode')
        self.assertFalse(self.calls('sudo'))
        self.assertTrue(all(call[1] == '-Qi' or call[1:3] == ['-Rs', '--print'] for call in self.calls('pacman')))
        self.assertEqual(self.bindings.read_text(), '')

    def test_selector_cancellation_has_no_mutations(self):
        self.run_bash('main', INSTALLED_PACKAGES='opencode', FILTER_RESULT='1')
        self.assertFalse(self.calls('sudo'))
        self.assertEqual(self.bindings.read_text(), '')

    def test_piped_entrypoint_still_runs(self):
        self.packaged.unlink()
        result = subprocess.run(['bash'], input=SCRIPT.read_text(), env=self.env,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('System is clean', result.stdout)


if __name__ == '__main__':
    unittest.main()
