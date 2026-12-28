# Upstream fixtures

Fixtures pin [Omarchy](https://github.com/omacom/omarchy) sources for offline tests. Executable fixtures run only in temporary homes: generators create wrappers without executing them, and the default-tools helper uses a stubbed shim refresh. The upstream [MIT license](OMARCHY-LICENSE) is retained.

## Revisions

Catalogue entries record full commit IDs in `catalogues.json`:

| Revision | Commit | Fixtures |
| --- | --- | --- |
| 1.1.0 | [3d871ad](https://github.com/omacom/omarchy/tree/3d871adc4a01360a06ddc49b00b801e13d365d8e) | `legacy/Basecamp-1.1.0.desktop`, `legacy/Docker-1.1.0.desktop`, `legacy/Zoom-1.1.0.desktop`, `legacy/hyprland-1.1.0.conf` |
| 1.11.0 | [1746c75](https://github.com/omacom/omarchy/tree/1746c7556c312a9cc81bd7a53ede9d317e3c1860) | `legacy/bindings-1.11.0.conf` |
| 1.13.0 | [79bdb15](https://github.com/omacom/omarchy/tree/79bdb151d136baa6d7bd50d3fe519db877212c9b) | `legacy/omarchy-webapp-remove-1.13.0` |
| 2.0.0 | [acc1e2f](https://github.com/omacom/omarchy/tree/acc1e2f75728a8ea9cc594b01697fdadc10dbcce) | `legacy/omarchy-webapp-remove-2.0.0`, `legacy/omarchy-tui-remove-2.0.0` |
| 3.1.4 | [e58569b](https://github.com/omacom/omarchy/tree/e58569b947012eed458488e8c7777c5da27f7a9c) | `legacy/bindings-3.1.4.conf` |
| 3.3.0 | [8873f03](https://github.com/omacom/omarchy/tree/8873f03cb1bfef325cf61ffa8c2cca2ac98132ac) | `legacy/bindings-3.3.0.conf` |
| 3.5.0 | [76d09b2](https://github.com/omacom/omarchy/tree/76d09b29b75e878fbaa67279c08d339cd4538055) | `legacy/npx-install-3.5.0.sh` |
| 3.5.1 | [236a34b](https://github.com/omacom/omarchy/tree/236a34b23c3734b363f3e569ee75a8f5dd0a4969) | `legacy/npx-install-3.5.1.sh` |
| 3.8.4 | [8fcc9d6](https://github.com/omacom/omarchy/tree/8fcc9d6048af4cb0e3af8512c78049857a3b53dd) | `npx-install.sh`, `legacy/bindings-3.8.4.conf`, `legacy/omarchy-webapp-remove-3.8.4`, `legacy/omarchy-tui-remove-3.8.4` |
| 4.0.0 | [f002044](https://github.com/omacom/omarchy/tree/f0020448ca87329199de7cb12f2015ebc4a3e5e7) | `applications-4.0.0.lua`, `mise-install-4.0.0.sh` |
| 4.0.2 | [346e69e](https://github.com/omacom/omarchy/tree/346e69e1cec6c4e8924531874af6ba010a1bc99e) | Catalogue, `applications.lua` |
| Quattro | [959e49d](https://github.com/omacom/omarchy/tree/959e49dc52a60d35b299d4e13372bc74dd0797ae) | Catalogue |
| 4.0.4 | [c668141](https://github.com/omacom/omarchy/tree/c668141e9c42b13c80c9ca4ea108e11708c5e8a5) | Catalogue, `mise-install.sh` |
| Quattro | [10f1cbf](https://github.com/omacom/omarchy/tree/10f1cbf7cfbeb8771697dbd493d2f2562db99d7b) | Catalogue, `applications-10f1cbf.lua` |
| 4.0.6 | [237f1b4](https://github.com/omacom/omarchy/tree/237f1b4071a0bff2296c6d740ba2b9fd695ebfa0) | Catalogue |
| 4.5.0 | [ac2690c](https://github.com/omacom/omarchy/tree/ac2690cd7be4f47e4a255f5e2e78d904d436b068) | Catalogue and all `*-4.5.0.*` source fixtures |
| 4.6.0-rc3 | [68a637d](https://github.com/omacom/omarchy/tree/68a637db93ab5bdfcb839bff3005814445533ab4) | Catalogue, active region bindings and launcher removal helpers |
| Quattro | [c82aef5](https://github.com/omacom/omarchy/tree/c82aef5ea06b0bb53757085c5d377517be7c702b) | Catalogue with Tiny launcher and status packages, and the x86_64-only Secure Boot package |
| 4.6.0 | [1b37ae9](https://github.com/omacom/omarchy/tree/1b37ae97a9c2f52ed8ad156182f6b6505175d10e) | Stable catalogue including the x86_64-only Secure Boot package |
| 4.6.1 | [9cf54d3](https://github.com/omacom/omarchy/tree/9cf54d3968224fa84cb3e8e8c326b62a0f6f4a6c) | Shared 4.6.0 catalogue, helpers and bindings |
| 4.6.2 | [ce72105](https://github.com/omacom/omarchy/tree/ce72105dcd52e2708d291c824a55683700d11928) | Shared 4.6.0 catalogue and bindings, updated removal helpers, edition lists and generated webapp |
| 4.6.3 | [470ba00](https://github.com/omacom/omarchy/tree/470ba00c2fc246eaa5903863d9a81c48225687e1) | Shared 4.6.0 catalogue and bindings, 4.6.2 launcher helpers and edition lists, updated Hermes command layout |
| Quattro | [4c19ecc](https://github.com/omacom/omarchy/tree/4c19ecce33e99f250604e1a1283c48ef5b0d0b95) | Catalogue with the Apple Silicon exclusion and updated base packages |

The pre-4.0 development fixture `legacy/npm-install-bbdf873.sh` copies [the pnpm wrapper generator](https://github.com/omacom/omarchy/blob/bbdf873aec93e24bbccf62504c71d83b2fb07102/bin/omarchy-npm-install). Its short wrappers call `omarchy-npm-run` and include the binary name separately for aliases such as `playwright-cli`.

## Source paths and shared data

The catalogue extracts base packages from `install/omarchy-base.packages`, removable packages from `bin/omarchy-remove-preinstalls`, CLI tuples from `install/user/mise.sh`, and desktops from `applications/*.desktop`.

The 4.5 snapshot also records `platform_additions` from `install/omarchy-aarch64*.packages` and the separate `x86_64_only` exclusion list. These follow `bin/omarchy-pkg-defaults`: base, shared architecture additions, then platform additions. The `omarchy-other.packages` ISO availability list is not a default set. Older snapshots omit these fields.

Binding fixtures copy `default/hypr/bindings/applications.lua`; installer fixtures copy `bin/omarchy-mise-install` or `bin/omarchy-npx-install`. The 4.5 fixtures also copy `etc/mise/conf.d/omarchy-tools.toml` and `bin/omarchy-mise-default-tools`.

Shared fixtures preserve these verified equivalences:

- `applications.lua` is identical in 4.0.2, 4.0.4, and 4.0.6.
- `mise-install.sh` is identical in 4.0.4, 4.0.6, and Quattro `10f1cbf`. It emits the same wrappers as the 4.0.2 generator for all 18 distinct tuples recorded in 4.0.2, 4.0.4, and Quattro `959e49d`.
- The 4.0.6 package, drop, CLI, and launcher lists match 4.0.4. Native fixtures add the browser link handler.

`native_desktops` contains ownership-rejection cases; the first three catalogue snapshots did not record this field. In 4.5, `clis` is empty because provisioning no longer creates wrappers. `lazy_clis` and `runtimes` record declarations separately; aliases and Qwen's binary were checked against mise v2026.11.1.

The `4.6.0-rc3/` directory mirrors the contents of the three corresponding `bin/omarchy-*` scripts and the Lua files in `default/hypr/bindings/`. All six files are byte-identical at the 4.6.0 tag. The stable tests use these shared files and the stable catalogue. They execute the named removal helpers against temporary user launchers with notifications disabled. The default mise declaration file contains only comments and there is no wrapper installer in `install/user/mise.sh` at this tag.

Versions 4.6.1 through 4.6.3 reproduce the 4.6.0 catalogue apart from the commit ID. All six shared files still match in 4.6.1. In 4.6.2, `omarchy-webapp-remove` and `omarchy-tui-remove` gained help flags. The `4.6.2/` directory copies those two scripts from `bin/` and the two `default/regions/<region>/applications` files as `<region>.applications`. Its `Google Photos.desktop` came from running `omarchy-webapp-install "Google Photos" "https://photos.google.com/" google-photos` in an empty test home on 4.6.2. This installer quotes the URL, while the shipped desktop leaves it unquoted.

The 4.6.3 launcher installers, removal helpers, region lists and application bindings match 4.6.2 byte for byte. The Hermes regression in `test_v460.py` models the command and backup paths from [Omarchy’s 4.6.3 installer test](https://github.com/omacom/omarchy/blob/470ba00c2fc246eaa5903863d9a81c48225687e1/test/shell.d/hermes-install-test.sh). The [4.6.3 helper](https://github.com/omacom/omarchy/blob/470ba00c2fc246eaa5903863d9a81c48225687e1/bin/omarchy-install-hermes-cli) still rejects `--owns`.

Quattro `4c19ecc` uses the same application bindings, region lists and removal helpers as 4.6.2. Its [Lua helpers](https://github.com/omacom/omarchy/blob/4c19ecce33e99f250604e1a1283c48ef5b0d0b95/default/hypr/helpers.lua) wrap application commands with `omarchy-launch-app --`. The development catalogue records the literal Apple Silicon exception in `bin/omarchy-pkg-defaults` under `platform_exclusions`. The x86-only list is empty there. Neither snapshot includes hardware-specific ISO extras from `install/omarchy-other-aarch64.packages`.

The `legacy/` directory pins pre-4 (`v1.1.0`–`v3.8.4`) desktops (`applications/*.desktop`), `config/hypr/bindings.conf` revisions, early `bin/omarchy-npx-install` generators, and `bin/omarchy-webapp-remove` / `bin/omarchy-tui-remove` helpers for isolated offline tests in `tests/test_legacy.py`.

## Refresh fixtures

Use Python 3.11+ to extract a pinned revision from a local Omarchy checkout:

```bash
python3 tests/fixtures/extract_catalogue.py your_omarchy_checkout v4.6.3
python3 tests/fixtures/extract_catalogue.py your_omarchy_checkout 4c19ecce33e99f250604e1a1283c48ef5b0d0b95
```

All five older catalogue entries were reproduced before adding 4.5. Recheck shared-generator equivalence when changing tuples, and refresh snapshots deliberately. Tests must not depend on floating upstream content. The cleaner itself remains self-contained Bash.
