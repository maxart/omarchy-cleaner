"""4.6 package, launcher and region contracts in disposable homes."""
from pathlib import Path
import shutil
import subprocess
import unittest

import test_cleaner as harness


FIXTURES = harness.FIXTURES / '4.6.0-rc3'
CATALOGUE = harness.CATALOGUES['v4.6.0']


class Compatibility460Tests(unittest.TestCase):
    setUp = harness.CleanerTests.setUp
    run_bash = harness.CleanerTests.run_bash
    calls = harness.CleanerTests.calls
    desktop = harness.CleanerTests.desktop

    def install_helper(self, name):
        helper = self.bin / name
        shutil.copyfile(FIXTURES / name, helper)
        helper.chmod(0o755)

    def load_regions(self):
        shutil.copyfile(FIXTURES / 'applications.lua', self.packaged)
        shutil.copytree(FIXTURES / 'regions', self.packaged.parent / 'regions')
        self.install_helper('omarchy-region')
        self.region = self.root / 'region'
        self.env['OMARCHY_REGION_FILE'] = str(self.region)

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

    def test_pacman_clis_and_empty_mise_file(self):
        helper = self.bin / 'omarchy-mise-default-tools'
        shutil.copyfile(harness.FIXTURES / 'mise-default-tools-4.5.0.sh', helper)
        helper.chmod(0o755)
        Path(self.env['OMARCHY_MISE_CONFIG_PATH']).write_text('# no tool declarations\n')
        self.assertEqual(self.run_bash('get_installed_npm_clis'), '')
        self.assertEqual(set(self.run_bash('get_installed_packages',
                             INSTALLED_PACKAGES='pi-coding-agent playwright-cli').splitlines()),
                         {'pi-coding-agent', 'playwright-cli'})
