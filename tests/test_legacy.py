"""Pre-4 (v1.1.0-v3.8.4) package, launcher, helper, CLI and binding tests."""
from pathlib import Path
import re
import shutil
import subprocess
import unittest

import test_cleaner as harness


FIXTURES = harness.FIXTURES / 'legacy'


class LegacyPre4Tests(unittest.TestCase):
    setUp = harness.CleanerTests.setUp
    run_bash = harness.CleanerTests.run_bash
    calls = harness.CleanerTests.calls
    desktop = harness.CleanerTests.desktop

    def install_legacy_helper(self, fixture_name, installed_name):
        helper = self.bin / installed_name
        shutil.copyfile(FIXTURES / fixture_name, helper)
        helper.chmod(0o755)
        return helper

    def install_noop_tool(self, name):
        tool = self.bin / name
        tool.write_text('#!/bin/bash\nexit 0\n')
        tool.chmod(0o755)
        return tool

    def use_legacy_bindings(self, fixture_name):
        if self.bindings.exists():
            self.bindings.unlink()
        if self.packaged.exists():
            self.packaged.unlink()
        legacy_conf = self.home / '.config/hypr/bindings.conf'
        shutil.copyfile(FIXTURES / fixture_name, legacy_conf)
        return legacy_conf

    def test_legacy_pre4_catalogue_and_descriptions(self):
        active_apps = self.run_bash('printf "%s\\n" "${DEFAULT_APPS[@]}"').splitlines()
        self.assertEqual(len(active_apps), len(set(active_apps)))
        for pkg in (
            '1password-beta', '1password-cli', 'aether', 'kdenlive', 'libreoffice-fresh',
            'obs-studio', 'obsidian', 'pinta', 'signal-desktop', 'spotify', 'typora',
            'xournalpp', 'omarchy-chromium', 'obsidian-bin', 'localsend-bin',
            'lazydocker-bin', 'zoom', 'dropbox-cli',
        ):
            self.assertIn(pkg, active_apps)

        source = harness.SCRIPT.read_text()
        block = re.search(r'^DEFAULT_APPS=\(\n(.*?)^\)$', source, re.M | re.S).group(1)
        commented = set(re.findall(r'^\s*#\s*"([^"]+)"', block, re.M))
        for base_pkg in (
            'blueberry', 'clipse-bin', 'elephant', 'hyprshot',
            'omarchy-lazyvim', 'walker', 'wofi', 'wl-screenrec',
        ):
            self.assertIn(base_pkg, commented)
            self.assertNotIn(base_pkg, active_apps)

        webapps = self.run_bash('printf "%s\\n" "${DEFAULT_WEBAPPS[@]}"').splitlines()
        tuis = self.run_bash('printf "%s\\n" "${DEFAULT_TUIS[@]}"').splitlines()
        self.assertIn('Omarchy Manual', webapps)
        self.assertIn('Cliamp', tuis)
        self.assertEqual(self.run_bash('webapp_domains_for "omarchy manual"').strip(), 'manuals.omamix.org')
        self.assertTrue(self.run_bash('curated_description_for webapp "Omarchy Manual"').strip())
        self.assertTrue(self.run_bash('curated_description_for webapp Cliamp').strip())

    def test_v1x_to_v3x_launcher_detection_and_native_rejection(self):
        # Pinned v1.1.0 Basecamp (unquoted --name/--class) and Docker (alacritty)
        self.desktop('Basecamp', (FIXTURES / 'Basecamp-1.1.0.desktop').read_text())
        self.desktop('Docker', (FIXTURES / 'Docker-1.1.0.desktop').read_text())
        # v1.11-v1.13 quoted chromium --app= webapps
        self.desktop(
            'Omarchy Manual',
            '[Desktop Entry]\nName=Omarchy Manual\n'
            'Exec=chromium --new-window --ozone-platform=wayland '
            '--app="https://manuals.omamix.org/2/the-omarchy-manual" '
            '--name="Omarchy Manual" --class="Omarchy Manual"\nType=Application\n',
        )
        self.desktop(
            'Google Photos',
            '[Desktop Entry]\nName=Google Photos\n'
            'Exec=chromium --new-window --ozone-platform=wayland '
            '--app="https://photos.google.com/" '
            '--name="Google Photos" --class="Google Photos"\nType=Application\n',
        )
        # v3.0.2-v3.1.7 $TERMINAL Disk Usage and v3.7.0 Cliamp
        self.desktop(
            'Disk Usage',
            "[Desktop Entry]\nName=Disk Usage\n"
            "Exec=$TERMINAL --class=TUI.float -e bash -c 'dust -r; read -n 1 -s'\nType=Application\n",
        )
        self.desktop(
            'Cliamp',
            '[Desktop Entry]\nName=Cliamp\n'
            'Exec=xdg-terminal-exec --app-id=TUI.tile -e cliamp\nType=Application\n',
        )
        # Native v1.1.0 Zoom.desktop must be rejected even though Zoom is in DEFAULT_WEBAPPS
        self.desktop('Zoom', (FIXTURES / 'Zoom-1.1.0.desktop').read_text())
        # Native chromium override must not be offered
        self.desktop(
            'chromium',
            '[Desktop Entry]\nName=Chromium\n'
            'Exec=/usr/bin/chromium --ozone-platform=wayland %U\nType=Application\n',
        )

        installed = set(self.run_bash('get_installed_webapps').splitlines())
        for expected in ('Basecamp', 'Docker', 'Omarchy Manual', 'Google Photos', 'Disk Usage', 'Cliamp'):
            self.assertIn(expected, installed)
        self.assertNotIn('Zoom', installed)
        self.assertNotIn('chromium', installed)

        # v2.0-v3.0.1 terminal TUI launchers across alacritty, ghostty, kitty
        for terminal in ('alacritty', 'ghostty', 'kitty'):
            with self.subTest(terminal=terminal):
                self.desktop(
                    'Docker',
                    f'[Desktop Entry]\nName=Docker\nExec={terminal} --class TUI.tile -e lazydocker\n',
                )
                self.desktop(
                    'Disk Usage',
                    f"[Desktop Entry]\nName=Disk Usage\n"
                    f"Exec={terminal} --class TUI.float -e bash -c 'dust -r; read -n 1 -s'\n",
                )
                self.run_bash('is_webapp_installed Docker')
                self.run_bash('is_webapp_installed "Disk Usage"')

        # Rejection cases: spoofed domain, wrong name, unquoted multiword, secondary action, symlink
        rejected = [
            ('HEY', 'Exec=chromium --new-window --ozone-platform=wayland '
                    '--app="https://app.hey.com.evil.example/" --name="HEY" --class="HEY"'),
            ('HEY', 'Exec=chromium --new-window --ozone-platform=wayland '
                    '--app="https://app.hey.com" --name="Other" --class="Other"'),
            ('Google Photos', 'Exec=chromium --new-window --ozone-platform=wayland '
                              '--app="https://photos.google.com/" --name=Google Photos --class=Google Photos'),
            ('Cliamp', 'Exec=my-player\n[Desktop Action Play]\n'
                       'Exec=xdg-terminal-exec --app-id=TUI.tile -e cliamp'),
        ]
        for name, body in rejected:
            with self.subTest(rejected=name, body=body):
                self.desktop(name, '[Desktop Entry]\nType=Application\n' + body + '\n')
                self.run_bash('is_webapp_installed "$NAME"', expected=1, NAME=name)

        real_file = self.root / 'real-basecamp.desktop'
        shutil.copyfile(FIXTURES / 'Basecamp-1.1.0.desktop', real_file)
        link = self.home / '.local/share/applications/Basecamp.desktop'
        link.unlink()
        link.symlink_to(real_file)
        self.run_bash('is_webapp_installed Basecamp', expected=1)

    def test_v1x_missing_helper_fallback_and_modern_refusal(self):
        for helper in ('omarchy-webapp-remove', 'omarchy-tui-remove'):
            (self.bin / helper).unlink()
        # On a real Omarchy host even /usr/bin contains the removal helpers.
        # Give the temporary home just the ordinary tools this case needs.
        for program in ('bash', 'awk', 'find', 'rm', 'grep', 'readlink'):
            (self.bin / program).symlink_to(shutil.which(program))
        clean_path = str(self.bin)
        icon_dir = self.home / '.local/share/applications/icons'
        icon_dir.mkdir(parents=True)
        basecamp = self.desktop('Basecamp', (FIXTURES / 'Basecamp-1.1.0.desktop').read_text())
        docker = self.desktop('Docker', (FIXTURES / 'Docker-1.1.0.desktop').read_text())
        basecamp_icon = icon_dir / 'Basecamp.png'
        docker_icon = icon_dir / 'Docker.png'
        basecamp_icon.write_bytes(b'png')
        docker_icon.write_bytes(b'png')

        self.run_bash('remove_webapps Basecamp Docker', PATH=clean_path)
        self.assertFalse(basecamp.exists())
        self.assertFalse(docker.exists())
        self.assertTrue(basecamp_icon.exists())
        self.assertTrue(docker_icon.exists())
        self.assertFalse(self.calls('sudo'))

        chatgpt = self.desktop(
            'ChatGPT',
            '[Desktop Entry]\nName=ChatGPT\nExec=omarchy-launch-webapp https://chatgpt.com\n',
        )
        cliamp = self.desktop(
            'Cliamp',
            '[Desktop Entry]\nName=Cliamp\nExec=xdg-terminal-exec --app-id=TUI.tile -e cliamp\n',
        )
        self.run_bash('remove_webapps ChatGPT Cliamp', expected=2, PATH=clean_path)
        self.assertTrue(chatgpt.exists())
        self.assertTrue(cliamp.exists())

    def test_v113_and_v200_pinned_helpers_and_word_splitting_guard(self):
        self.install_legacy_helper('omarchy-webapp-remove-1.13.0', 'omarchy-webapp-remove')
        self.install_legacy_helper('omarchy-tui-remove-2.0.0', 'omarchy-tui-remove')
        icon_dir = self.home / '.local/share/applications/icons'
        icon_dir.mkdir(parents=True)

        basecamp = self.desktop('Basecamp', (FIXTURES / 'Basecamp-1.1.0.desktop').read_text())
        kept_hey = self.desktop(
            'HEY',
            '[Desktop Entry]\nName=HEY\n'
            'Exec=chromium --new-window --ozone-platform=wayland '
            '--app="https://app.hey.com" --name="HEY" --class="HEY"\n',
        )
        docker = self.desktop(
            'Docker',
            '[Desktop Entry]\nName=Docker\nExec=alacritty --class TUI.tile -e lazydocker\n',
        )
        kept_disk = self.desktop(
            'Disk Usage',
            "[Desktop Entry]\nName=Disk Usage\n"
            "Exec=alacritty --class TUI.float -e bash -c 'dust -r; read -n 1 -s'\n",
        )
        (icon_dir / 'Basecamp.png').write_bytes(b'png')
        # Omit Docker.png intentionally to verify v2.0.0 helper still removes Docker.desktop cleanly.
        self.run_bash('remove_webapps Basecamp Docker')
        self.assertFalse(basecamp.exists())
        self.assertFalse((icon_dir / 'Basecamp.png').exists())
        self.assertTrue(kept_hey.exists())
        self.assertFalse(docker.exists())
        self.assertTrue(kept_disk.exists())

        # v2.0.0 omarchy-webapp-remove splits multiword names in `for APP_NAME in $APP_NAMES`.
        self.install_legacy_helper('omarchy-webapp-remove-2.0.0', 'omarchy-webapp-remove')
        photos = self.desktop(
            'Google Photos',
            '[Desktop Entry]\nName=Google Photos\n'
            'Exec=omarchy-launch-webapp https://photos.google.com/\n',
        )
        bystander_google = self.desktop('Google', '[Desktop Entry]\nName=Google\nExec=custom-google\n')
        bystander_photos = self.desktop('Photos', '[Desktop Entry]\nName=Photos\nExec=custom-photos\n')
        self.run_bash('remove_webapps "Google Photos"')
        self.assertFalse(photos.exists())
        self.assertTrue(bystander_google.exists())
        self.assertTrue(bystander_photos.exists())

    def test_v384_pinned_helpers_remove_only_selected_launchers(self):
        self.install_legacy_helper('omarchy-webapp-remove-3.8.4', 'omarchy-webapp-remove')
        self.install_legacy_helper('omarchy-tui-remove-3.8.4', 'omarchy-tui-remove')
        self.install_noop_tool('omarchy-restart-walker')

        photos = self.desktop(
            'Google Photos',
            '[Desktop Entry]\nName=Google Photos\n'
            'Exec=omarchy-launch-webapp https://photos.google.com/\n',
        )
        hey = self.desktop(
            'HEY',
            '[Desktop Entry]\nName=HEY\nExec=omarchy-webapp-handler-hey %u\n',
        )
        cliamp = self.desktop(
            'Cliamp',
            '[Desktop Entry]\nName=Cliamp\nExec=xdg-terminal-exec --app-id=TUI.tile -e cliamp\n',
        )
        docker = self.desktop(
            'Docker',
            '[Desktop Entry]\nName=Docker\nExec=xdg-terminal-exec --app-id=TUI.tile -e lazydocker\n',
        )

        self.run_bash('remove_webapps "Google Photos" Cliamp')
        self.assertFalse(photos.exists())
        self.assertFalse(cliamp.exists())
        self.assertTrue(hey.exists())
        self.assertTrue(docker.exists())
        self.assertFalse(self.calls('sudo'))

    def test_v350_and_v351_pinned_npx_wrappers_and_tampering_guards(self):
        v350 = FIXTURES / 'npx-install-3.5.0.sh'
        v351 = FIXTURES / 'npx-install-3.5.1.sh'
        tuples_350 = [('opencode-ai', 'opencode'), ('@openai/codex', 'codex')]
        tuples_351 = [
            ('@google/gemini-cli', 'gemini'),
            ('@github/copilot', 'copilot'),
            ('@mariozechner/pi-coding-agent', 'pi'),
        ]
        for installer, pairs in ((v350, tuples_350), (v351, tuples_351)):
            for package, command in pairs:
                subprocess.run([str(installer), package, command], env=self.env, check=True)

        installed = set(self.run_bash('get_installed_npm_clis').splitlines())
        self.assertEqual(installed, {'opencode', 'codex', 'gemini', 'copilot', 'pi'})

        self.run_bash('remove_npm_clis opencode gemini')
        bin_dir = self.home / '.local/bin'
        self.assertFalse((bin_dir / 'opencode').exists())
        self.assertFalse((bin_dir / 'gemini').exists())
        self.assertTrue((bin_dir / 'codex').exists())
        self.assertTrue((bin_dir / 'copilot').exists())
        self.assertTrue((bin_dir / 'pi').exists())

        # Modified wrapper, unrecognized package, and symlink must all be preserved.
        (bin_dir / 'codex').write_text('#!/bin/bash\nexec npx --yes @openai/codex "$@"\n# custom\n')
        (bin_dir / 'copilot').write_text(
            '#!/bin/bash\nexec mise exec node@latest -- npx --yes @other/copilot "$@"\n'
        )
        target = self.root / 'real-pi'
        shutil.move(bin_dir / 'pi', target)
        (bin_dir / 'pi').symlink_to(target)

        self.assertEqual(self.run_bash('get_installed_npm_clis'), '')
        self.run_bash('remove_npm_clis codex copilot pi', expected=3)
        self.assertTrue((bin_dir / 'codex').exists())
        self.assertTrue((bin_dir / 'copilot').exists())
        self.assertTrue((bin_dir / 'pi').is_symlink())

    def test_legacy_conf_bindings_across_pinned_revisions(self):
        # v1.11.0: $webapp=, uwsm app -- signal-desktop, obsidian, lazydocker
        conf = self.use_legacy_bindings('bindings-1.11.0.conf')
        self.assertEqual(self.run_bash('printf "%s" "$BINDINGS_FILE"'), str(conf))
        for item, expected_substr in (
            ('ChatGPT', 'chatgpt.com'),
            ('Grok', 'grok.com'),
            ('HEY', 'app.hey.com'),
            ('YouTube', 'youtube.com'),
            ('WhatsApp', 'web.whatsapp.com'),
            ('Google Messages', 'messages.google.com'),
            ('X', 'https://x.com/'),
            ('signal-desktop', 'signal-desktop'),
            ('obsidian-bin', 'obsidian'),
            ('lazydocker-bin', 'lazydocker'),
        ):
            with self.subTest(rev='v1.11.0', item=item):
                found = self.run_bash('find_bindings_in_file "$ITEM" "$FILE"', ITEM=item, FILE=str(conf))
                self.assertIn(expected_substr, found)

        # v3.1.4: omarchy-launch-or-focus "^obsidian$" and signal
        conf = self.use_legacy_bindings('bindings-3.1.4.conf')
        self.assertIn(
            '"^obsidian$"',
            self.run_bash('find_bindings_in_file obsidian "$FILE"', FILE=str(conf)),
        )
        self.assertIn(
            'signal-desktop',
            self.run_bash('find_bindings_in_file signal-desktop "$FILE"', FILE=str(conf)),
        )

        # v3.3.0: omarchy-launch-opencode, ^signal$, ^obsidian$
        conf = self.use_legacy_bindings('bindings-3.3.0.conf')
        self.assertIn(
            'omarchy-launch-opencode',
            self.run_bash('find_bindings_in_file opencode "$FILE"', FILE=str(conf)),
        )
        self.assertIn(
            '^signal$',
            self.run_bash('find_bindings_in_file signal-desktop "$FILE"', FILE=str(conf)),
        )
        self.assertIn(
            '^obsidian$',
            self.run_bash('find_bindings_in_file obsidian "$FILE"', FILE=str(conf)),
        )

        # v3.8.4: omarchy-launch-or-focus-tui cliamp, ^signal$, ^obsidian$, and end-to-end cleanup
        conf = self.use_legacy_bindings('bindings-3.8.4.conf')
        self.assertIn(
            'cliamp',
            self.run_bash('find_bindings_in_file cliamp "$FILE"', FILE=str(conf)),
        )
        original = conf.read_text()
        self.desktop(
            'ChatGPT',
            '[Desktop Entry]\nName=ChatGPT\nExec=omarchy-launch-webapp https://chatgpt.com\n',
        )
        self.run_bash('REMOVE_BINDINGS=true; remove_items --webapps-- ChatGPT')
        updated = conf.read_text()
        self.assertNotIn('chatgpt.com', updated)
        self.assertIn('omarchy-launch-or-focus-tui cliamp', updated)
        self.assertIn('File manager', updated)
        backups = list(conf.parent.glob('bindings.conf.backup.*'))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(), original)

    def test_legacy_bind_without_d_zoom_guard_and_hyprland_conf_fallback(self):
        if self.bindings.exists():
            self.bindings.unlink()
        if self.packaged.exists():
            self.packaged.unlink()

        # v1.1-v1.10 kept personal webapp shortcuts directly in hyprland.conf.
        hyprland_conf = self.home / '.config/hypr/hyprland.conf'
        shutil.copyfile(FIXTURES / 'hyprland-1.1.0.conf', hyprland_conf)
        original = hyprland_conf.read_text()
        self.assertEqual(self.run_bash('printf "%s" "$BINDINGS_FILE"'), str(hyprland_conf))
        self.desktop(
            'ChatGPT',
            '[Desktop Entry]\nName=ChatGPT\n'
            'Exec=chromium --new-window --ozone-platform=wayland '
            '--app="https://chatgpt.com" --name="ChatGPT" --class="ChatGPT"\n',
        )
        self.run_bash('REMOVE_BINDINGS=true; remove_items --webapps-- ChatGPT')
        updated = hyprland_conf.read_text()
        self.assertNotIn('chatgpt.com', updated)
        self.assertIn('source = ~/.config/hypr/monitors.conf', updated)
        self.assertIn('$music = spotify', updated)
        self.assertIn('env = GDK_SCALE,2', updated)
        self.assertIn('https://grok.com', updated)
        backups = list(hyprland_conf.parent.glob('hyprland.conf.backup.*'))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(), original)

        # bind (without d) matching, comment preservation, and native zoom vs Zoom webapp guard.
        conf = self.home / '.config/hypr/bindings.conf'
        conf.write_text(
            '# bind = SUPER, A, exec, $webapp="https://chatgpt.com"\n'
            'bind = SUPER, Z, exec, uwsm app -- zoom\n'
            'bind = SUPER SHIFT, Z, exec, omarchy-launch-webapp "https://app.zoom.us/wc/home"\n'
            'bind = SUPER ALT, Z, exec, $webapp="https://app.zoom.us/wc/home"\n'
            'bind = SUPER, M, exec, omarchy-launch-webapp "https://manuals.omamix.org/2/the-omarchy-manual"\n'
        )
        self.assertEqual(self.run_bash('printf "%s" "$BINDINGS_FILE"'), str(conf))
        self.assertEqual(self.run_bash('find_bindings_in_file ChatGPT "$FILE"', FILE=str(conf)), '')
        zoom_pkg = self.run_bash('find_bindings_in_file zoom "$FILE"', FILE=str(conf)).splitlines()
        self.assertEqual(zoom_pkg, ['bind = SUPER, Z, exec, uwsm app -- zoom'])
        zoom_web = self.run_bash('find_bindings_in_file Zoom "$FILE"', FILE=str(conf)).splitlines()
        self.assertEqual(
            zoom_web,
            [
                'bind = SUPER SHIFT, Z, exec, omarchy-launch-webapp "https://app.zoom.us/wc/home"',
                'bind = SUPER ALT, Z, exec, $webapp="https://app.zoom.us/wc/home"',
            ],
        )
        manual_web = self.run_bash('find_bindings_in_file "Omarchy Manual" "$FILE"', FILE=str(conf)).splitlines()
        self.assertEqual(
            manual_web,
            ['bind = SUPER, M, exec, omarchy-launch-webapp "https://manuals.omamix.org/2/the-omarchy-manual"'],
        )


if __name__ == '__main__':
    unittest.main()
