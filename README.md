# Omarchy Cleaner

Choose which default [Omarchy](https://github.com/omacom/omarchy) packages, webapps, terminal launchers, and CLI tools to remove through an interactive terminal menu.

## Run

To run this checkout, open an Omarchy terminal as your normal user and run:

```bash
./omarchy-cleaner.sh
```

To run the stable 3.4.0 release:

```bash
curl -fsSL https://raw.githubusercontent.com/maxart/omarchy-cleaner/v3.4.0/omarchy-cleaner.sh | bash
```

Type to filter, move with ↑ and ↓, and press Tab to select or deselect items. Enter opens the review. Nothing is preselected, and removal requires a separate confirmation.

In this checkout, fzf 0.60 or newer shows a description of the highlighted item beside the list or below it in a narrow terminal. Search still uses the original item labels. To use the classic picker, run `OMARCHY_CLEANER_SELECTOR=gum ./omarchy-cleaner.sh`. Cleaner also falls back to gum if the preview picker is unavailable. In the classic picker and the 3.4.0 release, descriptions appear at review.

## Compatibility

Cleaner checks what is installed, including on machines upgraded across releases. The source audit covers 79 upstream tags from 1.1.0 through [4.6.0](https://github.com/omacom/omarchy/tree/1b37ae97a9c2f52ed8ad156182f6b6505175d10e).

The [4.6.1 source comparison](https://github.com/omacom/omarchy/tree/9cf54d3968224fa84cb3e8e8c326b62a0f6f4a6c) found the same catalogue, launcher removal helpers, and application shortcuts as 4.6.0. Live testing remains on 4.6.0.

| Omarchy | What the isolated tests exercise |
| --- | --- |
| 1.x and 2.x | Chromium webapp launchers, early terminal launchers, multiword names, and personal shortcuts in `hyprland.conf` or `bindings.conf`. |
| 3.x | Named removal helpers, legacy npx wrappers, and Hyprland launch-or-focus shortcuts. |
| 4.0 and 4.5 | Lua shortcuts, individual legacy wrappers, and the opt-out for the complete 4.5 mise tool set. |
| 4.6.0 and its RCs | Package-based CLI tools, an empty mise declaration file, terminal launchers, and both global and China webapp shortcuts. |

Cleaner 3.4.0 passed all 118 regression tests on the host and in an x86_64 global-edition VM upgraded from Omarchy 4.6.0-rc3 to the signed 4.6.0-1 Omarchy and settings packages. Through the piped entry point, cancelling at selection or final confirmation preserved the package inventory, launchers, and bindings. Selecting `fantasi` removed only that package. Removing Activity Monitor kept `btop`, and removing ChatGPT backed up the original bindings and removed its active shortcut. Switching the same guest to China bindings restored DeepSeek on that key. The Secure Boot package stayed installed throughout.

Earlier releases are covered by pinned fixtures. Cleaner 3.4.0-rc.1 also had live checks on a fresh 4.6.0-rc3 installation, and Cleaner 3.3 had live checks on 4.5.0 and 4.0.6. See the [previous guest results](docs/v4.5.0-compatibility.md) and [fixture revisions](tests/fixtures/README.md).

## What removal does

- **Packages:** previews the complete removal, keeps packages still required by other installed packages, then runs one `pacman -Rns` transaction with sudo. This removes unused dependencies and package backup configs too. A failed preview aborts removal; a changed plan keeps packages and their shortcuts. Avoid running another package manager during cleanup.
- **Webapps and terminal launchers:** uses Omarchy's named removal helper when available. On early 1.x installations without that command, Cleaner removes only the verified desktop file and leaves its icon. It uses the same fallback for multiword names on 2.0.0, whose helper splits those names. Items labelled **shortcut only** require shortcut-cleanup consent.
- **Individual CLI entries:** deletes recognized legacy wrappers in `~/.local/bin`. Customized files and symlinks stay.
- **Omarchy default CLI tools (all):** appears when the upstream helper reports active declarations. It opts out of the entire 4.5 default mise tool set, **including Node.js and uv**. Confirmation lists every tool. Individual lazy defaults cannot be removed separately. Installed tools, caches, personal/project declarations, and unselected legacy wrappers stay.

On 4.6.0, the new x86_64 Secure Boot package stays commented out. Fantasi and FlowTunes are package choices. Pi and Playwright CLI also appear as packages when installed that way. The empty 4.6 mise file produces no group entry. Regional webapps and the Activity Monitor and Herdr terminal launchers appear when detected. Removing a launcher keeps the underlying program.

Optional shortcut cleanup backs up your bindings, removes supported literal bindings, and disables packaged shortcuts before your personal overrides. It runs only for successful removals. On 4.6, Cleaner scopes new regional unbinds to the active edition. If you upgrade with an older unconditional `hl.unbind`, it still applies in both editions. Review it in your personal bindings if a regional shortcut is missing.

Computed or multiline bindings need manual editing. Cleaner skips packaged shortcut discovery when it cannot safely read the binding switches in `hyprland.lua`. Ambiguous bracket syntax can also cause it to skip personal shortcuts, including shell `[[ ... ]]` expressions in legacy `.conf` files. In those cases a removed app can keep a shortcut.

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

Tests use temporary homes and stubbed removal commands. GitHub Actions runs both selectors. Locally the terminal tests use available versions of gum and fzf, or the binaries specified by `CLEANER_TEST_GUM` and `CLEANER_TEST_FZF`. Runtime changes also require the [disposable VM workflow](skills/omarchy-vm-testing/SKILL.md).

See [contributor guidance](AGENTS.md), [fixture provenance](tests/fixtures/README.md), and [description sources](docs/item-descriptions.md).

## License

[MIT](LICENSE).
