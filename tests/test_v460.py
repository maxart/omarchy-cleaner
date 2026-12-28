"""4.6 package, launcher and region contracts in disposable homes."""
from pathlib import Path
import os
import shutil
import subprocess
import unittest

import test_cleaner as harness


FIXTURES = harness.FIXTURES / '4.6.0-rc3'
PATCH_FIXTURES = harness.FIXTURES / '4.6.2'
# The 4.6.0–4.6.3 catalogue extractions differ only in their commit IDs.
CATALOGUE = harness.CATALOGUES['v4.6.0']


class Compatibility460Tests(unittest.TestCase):
    setUp = harness.CleanerTests.setUp
    run_bash = harness.CleanerTests.run_bash
    calls = harness.CleanerTests.calls
    desktop = harness.CleanerTests.desktop

    def install_helper(self, name, source=FIXTURES):
        helper = self.bin / name
        shutil.copyfile(source / name, helper)
        helper.chmod(0o755)

    def load_regions(self):
        shutil.copyfile(FIXTURES / 'applications.lua', self.packaged)
        shutil.copytree(FIXTURES / 'regions', self.packaged.parent / 'regions')
        self.install_helper('omarchy-region')
        self.region = self.root / 'region'
        self.env['OMARCHY_REGION_FILE'] = str(self.region)

    def isolate_path(self, *extra):
        # Keep the host's lazydocker, if any, out of the packaged binding check.
        for command in ('bash', 'awk', 'grep', 'sed', 'readlink', *extra):
            (self.bin / command).symlink_to(shutil.which(command))
        self.env['PATH'] = str(self.bin)

    def test_current_region_shortcut_only_and_edition_switch(self):
        self.load_regions()
        personal = 'o.bind("SUPER + SHIFT + A", "Personal", "my-command")\n'
        self.bindings.write_text(personal)
        global_apps = self.run_bash('get_installed_webapps').splitlines()
        self.assertIn('ChatGPT', global_apps)
        self.assertNotIn('DeepSeek', global_apps)
        self.run_bash('REMOVE_BINDINGS=true; remove_items --webapps-- ChatGPT')
        expected = 'if o and o.region and o.region() == "global" then hl.unbind("SUPER + SHIFT + A") end'
        self.assertIn(expected, self.bindings.read_text())
        self.assertTrue(self.bindings.read_text().endswith(personal))
        self.assertEqual(self.run_bash('find_packaged_unbind_keys ChatGPT'), '')
        self.region.write_text('cn\n')
        self.assertEqual(self.run_bash('find_packaged_unbind_keys DeepSeek'), 'SUPER + SHIFT + A\n')
        self.assertEqual(self.run_bash('find_packaged_unbind_keys ChatGPT'), '')
        # Evaluate the generated statement without a compositor on all three layouts.
        if lua := shutil.which('lua'):
            for region, count in [('global', 1), ('cn', 0), (None, 0)]:
                with self.subTest(region=region):
                    setup = 'o = {region = function() return "' + region + '" end}' if region else ''
                    subprocess.run([lua, '-'], input=f'local n=0\nhl={{unbind=function() n=n+1 end}}\n'
                                   f'{setup}\n{expected}\nassert(n == {count})', text=True, check=True)

    def test_region_requires_active_loader_supported_region_and_enabled_defaults(self):
        self.load_regions()
        self.region.write_text('../global')
        self.assertEqual(self.run_bash('find_packaged_unbind_keys ChatGPT'), '')
        self.region.write_text('cn\n')
        self.assertEqual(self.run_bash('find_packaged_unbind_keys Qwen'), 'SUPER + SHIFT + ALT + A\n')
        self.assertEqual(self.run_bash('find_packaged_unbind_keys omacalc').count('\n'), 2)
        config = self.bindings.with_name('hyprland.lua')
        config.write_text('omarchy_default_bindings = false\n')
        self.assertEqual(self.run_bash('find_packaged_unbind_keys DeepSeek'), '')
        config.unlink()
        self.bindings.write_text('hl.unbind("SUPER + SHIFT + A")\n')
        self.assertEqual(self.run_bash('find_packaged_unbind_keys DeepSeek'), '')
        self.packaged.write_text('-- Old installation with a leftover regions directory\n')
        self.assertEqual(self.run_bash('find_packaged_unbind_keys Qwen'), '')

    def test_commented_region_loader_and_global_switches(self):
        self.load_regions()
        loader = next(line for line in self.packaged.read_text().splitlines()
                      if 'bindings.regions.' in line)
        config = self.bindings.with_name('hyprland.lua')
        config.write_text('omarchy_default_bindings = false; -- personal\n--[=[\nomarchy_default_bindings = true\n]=]\n')
        self.assertEqual(self.run_bash('find_packaged_unbind_keys ChatGPT'), '')
        config.write_text('omarchy_default_bindings = some_function()\n')
        self.assertEqual(self.run_bash('find_packaged_unbind_keys ChatGPT'), '')
        config.write_text('--[=[\nomarchy_default_bindings = false\n]=]\n')
        self.packaged.write_text('--[=[\n' + loader + '\n]=]\n')
        self.assertEqual(self.run_bash('find_packaged_unbind_keys ChatGPT'), '')
        self.packaged.write_text('\t' + loader.strip() + '\n')
        self.assertEqual(self.run_bash('find_packaged_unbind_keys ChatGPT'), 'SUPER + SHIFT + A\n')

    def test_secure_boot_is_catalogued_but_never_offered_by_default(self):
        self.assertIn('omarchy-boot-secure', CATALOGUE['x86_64_only'])
        self.assertIn('omarchy-boot-secure', CATALOGUE['base'])
        self.assertEqual(self.run_bash('get_installed_packages',
                                      INSTALLED_PACKAGES='omarchy-boot-secure fantasi'), 'fantasi\n')

    def test_quattro_platform_exclusions_and_retained_462_choices(self):
        current = harness.CATALOGUES['quattro-4c19ecc']
        self.assertEqual(current['x86_64_only'], [])
        self.assertEqual(current['platform_exclusions'], {'aarch64-apple': ['omarchy-boot-secure']})
        self.assertEqual(set(CATALOGUE['drop']) - set(current['drop']), {'pinta'})
        installed = 'omarchy-boot-secure omarchy-splashd ssh-tpm-agent pinta'
        self.assertEqual(self.run_bash('get_installed_packages', INSTALLED_PACKAGES=installed), 'pinta\n')

    def test_quattro_scoped_launch_commands_match_only_the_selected_program(self):
        self.packaged.unlink()
        launch = 'o.bind("SUPER + O", nil, "omarchy-launch-app -- obsidian --new-window")\n'
        launch += 'o.bind("SUPER + N", nil, { launch = "omarchy-launch-app -- obsidian" })\n'
        plugin = 'o.bind("SUPER + C", nil, "omarchy-launch-app -- docker compose up")\n'
        keep = ('o.bind("SUPER + D", nil, "omarchy-launch-app -- docker ps")\n'
                'o.bind("SUPER + L", nil, "omarchy-launch-app -- lazydocker")\n'
                'o.bind("SUPER + P", nil, "omarchy-launch-app -- obsidian-personal")\n'
                'o.bind("SUPER + A", nil, "omarchy-launch-app -- obsidian && other")\n'
                'o.bind("SUPER + B", nil, "omarchy-launch-app -- " .. program)\n')
        self.bindings.write_text(launch + keep + plugin)
        self.assertEqual(self.run_bash('find_app_bindings obsidian'), launch)
        self.assertEqual(self.run_bash('find_app_bindings docker-compose'), plugin)
        self.run_bash('cleanup_bindings obsidian docker-compose')
        self.assertEqual(self.bindings.read_text(), keep)

    def test_quattro_launch_or_focus_checks_the_actual_command(self):
        self.bindings.unlink()
        legacy = self.bindings.with_suffix('.conf')
        prefix = 'bindd = SUPER SHIFT, O, Notes, exec, omarchy-launch-or-focus "^obsidian$" '
        other = prefix + '"omarchy-launch-app -- my-notes"\n'
        legacy.write_text(other + prefix + '"omarchy-launch-app -- obsidian"\n'
                          'bind = SUPER, O, exec, omarchy-launch-app -- obsidian\n')
        self.run_bash('cleanup_bindings obsidian')
        self.assertEqual(legacy.read_text(), other)

    def test_release_helpers_remove_only_selected_launchers(self):
        for helper in ('omarchy-tui-remove', 'omarchy-webapp-remove'):
            self.install_helper(helper)
        notifier = self.bin / 'omarchy-notification-send'
        notifier.write_text('#!/bin/sh\nexit 1\n')
        notifier.chmod(0o755)
        self.env['OMARCHY_REMOVE_NOTIFY'] = 'true'
        files = {name: self.desktop(name, CATALOGUE['desktops'][name])
                 for name in ('Herdr', 'Activity Monitor', 'Amap', 'Netflix')}
        self.run_bash('remove_webapps "Activity Monitor" Amap')
        self.assertFalse(files['Activity Monitor'].exists())
        self.assertFalse(files['Amap'].exists())
        self.assertTrue(files['Herdr'].exists())
        self.assertTrue(files['Netflix'].exists())
        self.assertFalse(self.calls('sudo'))

    def test_462_edition_launchers_and_conditional_docker_shortcut(self):
        self.load_regions()
        self.isolate_path()
        for region in ('global', 'cn'):
            with self.subTest(region=region):
                self.region.write_text(region + '\n')
                inventory = (PATCH_FIXTURES / f'{region}.applications').read_text()
                names = [line for line in inventory.splitlines() if line and not line.startswith('#')]
                entries = CATALOGUE['desktops'] | CATALOGUE['native_desktops']
                files = [self.desktop(name, entries[name]) for name in names]
                expected = set(names) & CATALOGUE['desktops'].keys()
                if region == 'global':
                    expected.add('Grok')  # Packaged shortcut without a launcher.
                offered = set(self.run_bash('get_installed_webapps').splitlines())
                for file in files:
                    file.unlink()
                self.assertEqual(offered, expected)
        self.assertEqual(self.run_bash('find_packaged_unbind_keys docker'), '')
        self.assertEqual(self.run_bash('find_packaged_unbind_keys obsidian'), 'SUPER + SHIFT + O\n')
        lazydocker = self.bin / 'lazydocker'
        lazydocker.write_text('#!/bin/sh\nexit 1\n')
        # o.cmd_present tests whether the file is readable, even without +x.
        self.assertEqual(self.run_bash('find_packaged_unbind_keys Docker'), 'SUPER + SHIFT + D\n')
        lazydocker.chmod(0o755)
        self.assertEqual(self.run_bash('find_packaged_unbind_keys Docker'), 'SUPER + SHIFT + D\n')
        lazydocker.chmod(0o111)
        if not os.access(lazydocker, os.R_OK):
            self.assertEqual(self.run_bash('find_packaged_unbind_keys Docker'), '')

    def test_462_package_and_shortcut_share_one_conditional_docker_key(self):
        self.load_regions()
        self.isolate_path('env', 'sort', 'wc', 'sha256sum', 'dirname', 'mkdir', 'mktemp', 'date',
                          'cp', 'chmod', 'cmp', 'mv')
        lazydocker = self.bin / 'lazydocker'
        lazydocker.touch()
        engine = 'o.bind("SUPER + E", "Containers", { tui = "docker ps" })\n'
        self.bindings.write_text(engine)
        # Model the executable disappearing when pacman removes the package.
        output = self.run_bash(
            'remove_packages() { mv -- "$LAZY" "$LAZY.removed" || return 1; REMOVED_PACKAGES=("$@"); }; main',
            LAZY=str(lazydocker), INSTALLED_PACKAGES='docker lazydocker',
            FILTER_SELECTION='📦 lazydocker ⌨\n🌐 Docker (shortcut only) ⌨', CONFIRM_RESULT='0')
        self.assertIn('Docker (shortcut only)', output)
        self.assertIn('Found 1 keyboard shortcut(s)', output)
        self.assertIn('Also removing 1 keyboard shortcut(s)', output)
        self.assertIn('Completed all 2 selected removal(s).', output)
        self.assertFalse(lazydocker.exists())
        self.assertFalse(self.calls('omarchy-tui-remove'))
        self.assertEqual(self.bindings.read_text().count('hl.unbind("SUPER + SHIFT + D")'), 1)
        self.assertTrue(self.bindings.read_text().endswith(engine))
        self.assertEqual(next(self.bindings.parent.glob('*.backup.*')).read_text(), engine)

    def test_462_herdr_launcher_cleanup_preserves_native_commands_and_overrides(self):
        self.load_regions()
        self.install_helper('omarchy-tui-remove', PATCH_FIXTURES)
        launcher = self.desktop('Herdr', CATALOGUE['desktops']['Herdr'])
        keep = ('o.bind("SUPER + CTRL + RETURN", "Personal", "my-command")\n'
                'o.bind("SUPER + H", nil, { tui = "herdr" })\n'
                'o.bind("SUPER + M", nil, { omarchy = "omarchy-launch-terminal-herdr" })\n'
                'o.bind("SUPER + T", nil, "terminal-herdr")\n')
        original = keep + 'o.bind("SUPER + L", nil, "omarchy-launch-terminal-herdr")\n'
        original += 'o.bind("SUPER + J", nil, { omarchy = "terminal-herdr" })\n'
        self.bindings.write_text(original)
        self.assertEqual(self.run_bash('find_packaged_unbind_keys Herdr'), 'SUPER + CTRL + RETURN\n')
        self.run_bash('REMOVE_BINDINGS=true; remove_items --webapps-- Herdr')
        self.assertFalse(launcher.exists())
        self.assertEqual(next(self.bindings.parent.glob('*.backup.*')).read_text(), original)
        self.assertTrue(self.bindings.read_text().endswith('hl.unbind("SUPER + CTRL + RETURN")\n\n' + keep))
        self.assertNotIn('Herdr', self.run_bash('get_installed_webapps').splitlines())
        self.assertFalse(self.calls('sudo'))

    def test_462_installer_quoted_url_is_checked_again_before_removal(self):
        self.install_helper('omarchy-webapp-remove', PATCH_FIXTURES)
        installed = (PATCH_FIXTURES / 'Google Photos.desktop').read_text()
        launcher = self.desktop('Google Photos', installed)
        self.assertIn('Google Photos', self.run_bash('get_installed_webapps').splitlines())
        for argument in ('"https://photos.google.com.evil.example/"',
                         '"https://photos.google.com@other.example/"',
                         '"https://photos.google.com/" "--another-argument"',
                         '"https://photos.google.com/with spaces"',
                         r'"https://photos.google.com/escaped\"quote"',
                         '"https://photos.google.com/'):
            with self.subTest(argument=argument):
                changed = installed.replace('"https://photos.google.com/"', argument)
                launcher.write_text(changed)
                self.run_bash('remove_webapps "Google Photos"', expected=1)
                self.assertEqual(launcher.read_text(), changed)
        # Omarchy accepts HTTP(S) schemes case-insensitively and keeps the case.
        launcher.write_text(installed.replace('https://photos.google.com/', 'HTTPS://Photos.Google.Com/'))
        self.run_bash('remove_webapps "Google Photos"')
        self.assertFalse(launcher.exists())
        self.assertFalse(self.calls('sudo'))

    def test_shortcut_only_confirmation_cannot_authorize_a_new_launcher(self):
        self.load_regions()
        desktop = self.home / '.local/share/applications/ChatGPT.desktop'
        incoming = self.root / 'new.desktop'
        incoming.write_text(CATALOGUE['desktops']['ChatGPT'])
        output = self.run_bash('print_confirmation_items webapp ChatGPT; cp -- "$NEW" "$DESKTOP"; '
                               'REMOVE_BINDINGS=true; remove_items --webapps-- ChatGPT',
                               expected=2, NEW=str(incoming), DESKTOP=str(desktop))
        self.assertIn('ChatGPT (shortcut only)', output)
        self.assertEqual(desktop.read_bytes(), incoming.read_bytes())
        self.assertEqual(self.bindings.read_text(), '')
        self.assertFalse(self.calls('omarchy-webapp-remove'))

    def test_same_name_custom_launchers_and_secondary_actions_are_preserved(self):
        custom = [
            ('Netflix', 'Exec=omarchy-launch-webapp https://example.org/'),
            ('Spotify', 'Exec=omarchy-webapp-handler-hey %u'),
            ('Amap', 'Exec=omarchy-launch-webapp https://www.amap.com.example.org/'),
            ('Activity Monitor', 'Exec=my-monitor\n[Desktop Action Stats]\nExec=omarchy-launch-tui btop'),
            ('Herdr', 'Exec=my-workspace\nExec=omarchy-launch-terminal-herdr'),
        ]
        for name, command in custom:
            with self.subTest(name=name):
                content = '[Desktop Entry]\nType=Application\n' + command + '\n'
                file = self.desktop(name, content)
                self.run_bash('remove_webapps "$NAME"', expected=1, NAME=name)
                self.assertEqual(file.read_text(), content)
        self.assertFalse(self.calls('omarchy-webapp-remove'))
        self.assertFalse(self.calls('omarchy-tui-remove'))

    def test_linked_launcher_and_icon_directories_preserve_shared_files(self):
        apps = self.home / '.local/share/applications'
        shared = self.root / 'upstream-desktops'
        apps.rename(shared)
        apps.symlink_to(shared, target_is_directory=True)
        desktop = self.desktop('Netflix', CATALOGUE['desktops']['Netflix'])
        self.run_bash('remove_webapps Netflix', expected=1)
        self.assertTrue(desktop.exists())
        apps.unlink()
        shared.rename(apps)
        icons = self.root / 'shared-icons'
        icons.mkdir()
        (apps / 'icons').symlink_to(icons, target_is_directory=True)
        icon = icons / 'Netflix.png'
        icon.write_text('personal')
        self.run_bash('remove_webapps Netflix')
        self.assertFalse(desktop.exists())
        self.assertEqual(icon.read_text(), 'personal')
        self.assertFalse(self.calls('omarchy-webapp-remove'))

    def test_nested_same_name_is_kept_before_recursive_helper(self):
        for name in ('Amap', 'Activity Monitor'):
            with self.subTest(name=name):
                desktop = self.desktop(name, CATALOGUE['desktops'][name])
                nested = desktop.parent / 'personal' / desktop.name
                nested.parent.mkdir(exist_ok=True)
                nested.write_text('custom')
                self.run_bash('remove_webapps "$NAME"', expected=1, NAME=name)
                self.assertTrue(desktop.exists())
                self.assertEqual(nested.read_text(), 'custom')
        self.assertFalse(self.calls('omarchy-webapp-remove'))
        self.assertFalse(self.calls('omarchy-tui-remove'))

    def test_spotify_native_web_and_shared_launcher(self):
        web = 'o.bind("SUPER + A", nil, { webapp = "https://open.spotify.com/" })\n'
        native = 'o.bind("SUPER + B", nil, "spotify")\n'
        shared = 'o.bind("SUPER + C", nil, { omarchy = "spotify" })\n'
        self.bindings.write_text(web + native + shared)
        self.assertEqual(self.run_bash('find_app_bindings Spotify'), web)
        self.assertEqual(self.run_bash('find_app_bindings spotify'), native)

    def test_463_hermes_desktop_command_is_kept_when_it_replaces_a_legacy_wrapper(self):
        command = self.home / '.local/bin/hermes'
        legacy = '#!/bin/bash\n# Written by omarchy-install-hermes-cli.\n'
        command.write_text(legacy)
        self.assertIn('hermes', self.run_bash('get_installed_npm_clis').splitlines())

        # The desktop installer saves the old command and exposes its own runtime.
        saved = command.parent / '.hermes-before-desktop.abcdef/hermes'
        saved.parent.mkdir()
        command.rename(saved)
        runtime = self.home / '.hermes/hermes-agent/.hermes/bin/hermes'
        runtime.parent.mkdir(parents=True)
        runtime.write_text('#!/bin/sh\ntouch "$CALL_LOG.executed"\n')
        runtime.chmod(0o755)
        desktop = f'#!/bin/sh\nexec "{runtime}" "$@"\n'
        command.write_text(desktop)
        command.chmod(0o755)

        self.run_bash('remove_npm_clis hermes', expected=1)
        self.assertNotIn('hermes', self.run_bash('get_installed_npm_clis').splitlines())
        self.assertEqual(command.read_text(), desktop)
        self.assertEqual(saved.read_text(), legacy)
        self.assertTrue(runtime.is_file())
        self.assertFalse(Path(str(self.log) + '.executed').exists())
        self.assertTrue(all(call[1:] == ['--owns'] for call in self.calls('omarchy-install-hermes-cli')))
        self.assertFalse(self.calls('sudo'))

    def test_pacman_clis_and_empty_mise_file(self):
        helper = self.bin / 'omarchy-mise-default-tools'
        shutil.copyfile(harness.FIXTURES / 'mise-default-tools-4.5.0.sh', helper)
        helper.chmod(0o755)
        Path(self.env['OMARCHY_MISE_CONFIG_PATH']).write_text('# no tool declarations\n')
        self.assertEqual(self.run_bash('get_installed_npm_clis'), '')
        self.assertEqual(set(self.run_bash('get_installed_packages',
                             INSTALLED_PACKAGES='pi-coding-agent playwright-cli').splitlines()),
                         {'pi-coding-agent', 'playwright-cli'})
