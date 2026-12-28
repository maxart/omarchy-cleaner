# Omarchy Cleaner

Choose which default [Omarchy](https://github.com/omacom/omarchy) packages, webapps, terminal launchers, and CLI tools to remove through an interactive terminal menu.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="media/omarchy-cleaner-3.5.png">
  <img src="media/omarchy-cleaner-3.5.gif" alt="Omarchy Cleaner previews Google Photos, keeps its shortcut, and shows the selected package, webapp and two additional dependencies with No highlighted.">
</picture>

[View a still screenshot](media/omarchy-cleaner-3.5.png) · [What's new in 3.5.1](docs/v3.5.1-release.md)

## Run

Open an Omarchy terminal as your normal user, without `sudo`. Paste this command to download the [latest stable release](https://github.com/maxart/omarchy-cleaner/releases/latest) and open the menu.

```bash
curl -fsSL https://github.com/maxart/omarchy-cleaner/releases/latest/download/omarchy-cleaner.sh | bash
```

1. Type to filter by name and move with **↑** and **↓**. With fzf 0.60 or newer, Cleaner 3.5 shows a description beside the list or below it in narrow terminals.
2. Press **Tab** to select or deselect items, then **Enter** to review them. Nothing is preselected. A ⌨ marks items with optional shortcut cleanup.
3. Check the list, including any extra dependencies. In 3.5, both shortcut cleanup and final removal default to **No**. Choose **Yes** or press **y** to approve each action. Press **Esc** at the final prompt to cancel everything.

Cleaner uses gum for prompts and falls back to its classic picker when live previews are unavailable. The classic picker shows descriptions at review.

### Other ways to run Cleaner

To verify the download first, save [`omarchy-cleaner.sh`](https://github.com/maxart/omarchy-cleaner/releases/latest/download/omarchy-cleaner.sh) and [`omarchy-cleaner.sh.sha256`](https://github.com/maxart/omarchy-cleaner/releases/latest/download/omarchy-cleaner.sh.sha256) in the same folder. Run this command in that folder to start Cleaner only if the checksum matches.

```bash
sha256sum -c omarchy-cleaner.sh.sha256 && bash omarchy-cleaner.sh
```

From a source checkout, run the script directly.

```bash
./omarchy-cleaner.sh
```

To use the classic picker, run `OMARCHY_CLEANER_SELECTOR=gum ./omarchy-cleaner.sh`.

## Compatibility

Cleaner checks what is installed, including on machines upgraded across releases. The source audit covers releases from 1.1.0 through [4.6.3](https://github.com/omacom/omarchy/releases/tag/v4.6.3). Omarchy 4.6.0 through 4.6.3 share the same default catalogue and application shortcuts.

Cleaner 3.5.1 recognizes webapps with a quoted URL from Omarchy’s installer, offers cleanup of Herdr’s launcher shortcut, and skips the conditional Docker shortcut when `lazydocker` is absent.

| Omarchy | What the isolated tests exercise |
| --- | --- |
| 1.x and 2.x | Chromium webapp launchers, early terminal launchers, multiword names, and personal shortcuts in `hyprland.conf` or `bindings.conf`. |
| 3.x | Named removal helpers, legacy npx wrappers, and Hyprland launch-or-focus shortcuts. |
| 4.0 and 4.5 | Lua shortcuts, individual legacy wrappers, and the opt-out for the complete 4.5 mise tool set. |
| 4.6.0–4.6.3 and 4.6.0 RCs | Package-based CLI tools, an empty mise declaration file, named removal helpers, and both global and China launchers and shortcuts. |
| [Quattro development snapshot](https://github.com/omacom/omarchy/tree/4c19ecce33e99f250604e1a1283c48ef5b0d0b95) | Updated package and platform lists and literal `omarchy-launch-app --` shortcuts. Pinta is still offered when installed. |

Cleaner 3.5.1 passed all 138 regression tests on the host and in an x86_64 guest running Omarchy 4.6.3-1. The [original 137 tests](docs/v3.5.1-release.md#validation) also passed on 4.6.0-1 through 4.6.2-1. Each patch release used a separate copy of the global 4.6.0 guest with only the signed `omarchy` and `omarchy-settings` packages upgraded. Quattro and ARM coverage is limited to source and fixture checks.

In live checks, cancellation and sudo refusal left packages, launchers and bindings unchanged. Removing Pinta changed only that package. Removing Herdr’s launcher kept the program and a personal shortcut on the same key. Cleaner also removed an installer-generated Google Photos launcher and made an exact backup of the bindings. After a switch to the China region, removing DeepSeek’s shortcut left Qwen’s active. The ChatGPT and Grok shortcuts were active again after switching back.

For earlier coverage, see the [3.5.0 release notes](docs/v3.5.0-release.md), [previous guest results](docs/v4.5.0-compatibility.md) and [fixture revisions](tests/fixtures/README.md).

## What removal does

- **Packages** — Cleaner previews the complete removal and keeps packages required by other installed packages. It checks the plan before and after sudo authentication. If a plan check fails or the list changes, Cleaner stops the whole selection. One `pacman -Rns` transaction removes the approved packages, unused dependencies and package backup configs. Avoid running another package manager during cleanup because the last check and the transaction are separate.
- **Webapps and terminal launchers** — Cleaner uses Omarchy's named removal helper when available. On early 1.x installations without that command, Cleaner removes only the verified desktop file and leaves its icon. It uses the same fallback for multiword names on 2.0.0, whose helper splits those names. Items labelled **shortcut only** require shortcut-cleanup consent.
- **Individual CLI entries** — Cleaner deletes recognized legacy wrappers in `~/.local/bin`. Customized files and symlinks stay. On Omarchy 4.6.3, Cleaner keeps the Hermes Desktop command and any wrappers its installer backed up.
- **Omarchy default CLI tools (all)** — This group appears when the upstream helper reports active declarations. It opts out of the entire 4.5 default mise tool set, **including Node.js and uv**. Confirmation lists every tool. Individual lazy defaults cannot be removed separately. Installed tools, caches, personal/project declarations, and unselected legacy wrappers stay.

On 4.6, the x86_64 Secure Boot package stays commented out. Fantasi and FlowTunes are package choices. Pi and Playwright CLI also appear as packages when installed that way. The empty 4.6 mise file produces no group entry. Regional webapps and the Activity Monitor and Herdr terminal launchers appear when detected. Removing a launcher keeps the underlying program.

Once removal starts, a failure in one category can leave other selected items removed. Check the summary for partial results.

Optional shortcut cleanup backs up your bindings, removes supported literal bindings, and disables packaged shortcuts before your personal overrides. It runs only for successful removals. When a package and a launcher share a shortcut, Cleaner counts it once.

On 4.6, Cleaner scopes new regional unbinds to the active edition. If you upgrade with an older unconditional `hl.unbind`, it still applies in both editions. Review it in your personal bindings if a regional shortcut is missing.

Computed or multiline bindings need manual editing. Cleaner skips packaged shortcut discovery when it cannot safely read the binding switches in `hyprland.lua`. Ambiguous bracket syntax can also cause it to skip personal shortcuts, including shell `[[ ... ]]` expressions in legacy `.conf` files. In those cases a removed app can keep a shortcut.

The CLI group also backs up existing mise settings and attempts recovery if shim refresh fails. Conflicting personal ignore lists and linked settings are refused.

## Customize the catalogue

Edit `DEFAULT_APPS`, `DEFAULT_WEBAPPS`, `DEFAULT_TUIS`, or `DEFAULT_NPM_CLIS` in the script. Uncomment package entries to expand the offering. When adding a webapp, include its hostname in `webapp_domains_for` and its description in `curated_description_for`. Older entries remain available when detected. The 4.5 CLI group covers the complete upstream declaration file.

Architecture-specific packages are grouped in a commented section. Some provide boot, firmware, graphics, or audio support; inclusion does not mean they are safe to remove.

## Development

Run these checks from the project directory.

```bash
bash -n omarchy-cleaner.sh
shellcheck omarchy-cleaner.sh
python3 -m unittest discover -s tests -v
```

Tests use temporary homes and stubbed removal commands. GitHub Actions runs both selectors. Locally the terminal tests use available versions of gum and fzf, or the binaries specified by `CLEANER_TEST_GUM` and `CLEANER_TEST_FZF`. Runtime changes also require the [disposable VM workflow](skills/omarchy-vm-testing/SKILL.md).

See [contributor guidance](AGENTS.md), [fixture provenance](tests/fixtures/README.md), and [description sources](docs/item-descriptions.md).

## License

[MIT](LICENSE).
