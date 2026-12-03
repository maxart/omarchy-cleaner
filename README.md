# Omarchy Cleaner

Choose which default [Omarchy](https://github.com/omacom/omarchy) packages, webapps, terminal launchers, and CLI tools to remove through an interactive terminal menu.

## Run

To run this checkout, open an Omarchy terminal as your normal user and run:

```bash
./omarchy-cleaner.sh
```

To run the published version from `main`:

```bash
curl -fsSL https://raw.githubusercontent.com/maxart/omarchy-cleaner/main/omarchy-cleaner.sh | bash
```

Type to filter, press Tab to select items, then Enter to review descriptions and confirm. Nothing is preselected.

## Compatibility

Cleaner checks what is installed, including on machines upgraded across releases. The source audit covers the 78 available upstream tags from 1.1.0 through 4.6.0-rc3, plus [Quattro at `157f6a4`](https://github.com/omacom/omarchy/tree/157f6a4a9d4e17eef69de6b55392183aca96e63d).

| Omarchy | What the isolated tests exercise |
| --- | --- |
| 1.x and 2.x | Chromium webapp launchers, early terminal launchers, multiword names, and personal shortcuts in `hyprland.conf` or `bindings.conf`. |
| 3.x | Named removal helpers, legacy npx wrappers, and Hyprland launch-or-focus shortcuts. |
| 4.0 and 4.5 | Lua shortcuts, individual legacy wrappers, and the opt-out for the complete 4.5 mise tool set. |
| 4.6.0-rc3 | Package-based CLI tools, an empty mise declaration file, terminal launchers, and both global and China webapp shortcuts. |

On a fresh x86_64 installation of Omarchy 4.6.0-rc3 (global edition), all 116 regression tests passed. Live checks through the piped entry point verified that cancelling kept packages, launchers, and shortcuts intact. Removing ChatGPT removed its active Hyprland shortcut and backed up the original bindings. Removing Activity Monitor kept `btop` installed even with desktop notifications unavailable. Selecting `fantasi` removed only that package.

Coverage for earlier releases and the China edition comes from pinned upstream fixtures. Cleaner 3.3 also had live checks on Omarchy 4.5.0 and 4.0.6. See the [previous guest results](docs/v4.5.0-compatibility.md) and [fixture revisions](tests/fixtures/README.md).

## What removal does

- **Packages:** previews the complete removal, keeps packages still required by other installed packages, then runs one `pacman -Rns` transaction with sudo. This removes unused dependencies and package backup configs too. A failed preview aborts removal; a changed plan keeps packages and their shortcuts. Avoid running another package manager during cleanup.
- **Webapps and terminal launchers:** uses Omarchy's named removal helper when available. On early 1.x installations without that command, Cleaner removes only the verified desktop file and leaves its icon. It uses the same fallback for multiword names on 2.0.0, whose helper splits those names. Items labelled **shortcut only** require shortcut-cleanup consent.
- **Individual CLI entries:** deletes recognized legacy wrappers in `~/.local/bin`. Customized files and symlinks stay.
- **Omarchy default CLI tools (all):** appears when the upstream helper reports active declarations. It opts out of the entire 4.5 default mise tool set, **including Node.js and uv**. Confirmation lists every tool. Individual lazy defaults cannot be removed separately. Installed tools, caches, personal/project declarations, and unselected legacy wrappers stay.

On 4.6, Fantasi and FlowTunes are package choices. Pi and Playwright CLI also appear as packages when installed that way. The empty 4.6 mise file produces no group entry. Regional webapps and the Activity Monitor and Herdr terminal launchers appear when detected. Removing a launcher keeps the underlying program.

Optional shortcut cleanup backs up your bindings, removes supported literal bindings, and disables packaged shortcuts before your personal overrides. It runs only for successful removals. On 4.6, unbinds for regional defaults apply only in the corresponding edition, so a later switch between global and China preserves the other edition’s shortcuts. Computed or multiline bindings need manual editing.

The CLI group also backs up existing mise settings and attempts recovery if shim refresh fails. Conflicting personal ignore lists and linked settings are refused.

## Customize the catalogue

Edit `DEFAULT_APPS`, `DEFAULT_WEBAPPS`, `DEFAULT_TUIS`, or `DEFAULT_NPM_CLIS` in the script. Uncomment package entries to expand the offering. When adding a webapp, include its hostname in `webapp_domains_for` and its description in `curated_description_for`. Older entries remain available when detected. The 4.5 CLI group covers the complete upstream declaration file.

Architecture-specific packages are grouped in a commented section. Some provide boot, firmware, graphics, or audio support; inclusion does not mean they are safe to remove.

## Development

Run the isolated checks:

```bash
bash -n omarchy-cleaner.sh
shellcheck omarchy-cleaner.sh
python3 -m unittest discover -s tests -v
```

Tests use temporary homes and stubbed removal commands. GitHub Actions runs these checks; real-gum selector tests run when `gum` is available. Runtime changes also require the [disposable VM workflow](skills/omarchy-vm-testing/SKILL.md).

See [contributor guidance](AGENTS.md), [fixture provenance](tests/fixtures/README.md), and [description sources](docs/item-descriptions.md).

## License

[MIT](LICENSE).
