#!/bin/bash

# Omarchy Cleaner - Remove unwanted default applications from Omarchy
# Enhanced with gum for a better TUI experience

# Version
VERSION="3.5.1"

# Configuration
# Omarchy migrated Hyprland config from *.conf to *.lua; support whichever the
# user has (prefer the current .lua format, fall back to legacy .conf).
BINDINGS_FILE=""
# Early releases kept personal shortcuts directly in hyprland.conf.
for candidate in "$HOME/.config/hypr/bindings.lua" "$HOME/.config/hypr/bindings.conf" "$HOME/.config/hypr/hyprland.conf"; do
    if [[ -f "$candidate" ]]; then
        BINDINGS_FILE="$candidate"
        break
    fi
done
if [[ -f "$HOME/.config/hypr/hyprland.lua" ]]; then
    BINDINGS_FILE="$HOME/.config/hypr/bindings.lua"
fi
REMOVE_BINDINGS=false
PACKAGED_DOCKER_ENABLED=""
# Package name -> pacman description, filled by load_package_descriptions.
declare -A PACKAGE_DESCRIPTIONS=()
declare -A CONFIRMED_SHORTCUT_ONLY=()
PLANNED_PACKAGES=()
PACKAGE_PLAN_READY=false
MISE_DEFAULTS_ITEM="Omarchy default CLI tools (all)"
PLANNED_MISE_TOOLS=()
MISE_PLAN_READY=false

# App
# Lists from: https://github.com/omacom/omarchy/tree/v4.6.2/install
# Also retain older defaults and cover Quattro 4c19ecc when installed.
# Apps Omarchy itself offers to drop live in: bin/omarchy-remove-preinstalls
DEFAULT_APPS=(
    # Packages offered for removal. Floor is Omarchy 4's omarchy-remove-preinstalls
    # drop list; extra reach (docker, chromium, …) stays offered too.
    "aether"
    "cliamp"
    "fantasi"
    "flowtunes"
    "hype"
    "kdenlive"
    "libreoffice-fresh"
    "xournalpp"
    "pinta"
    "signed"
    "obsidian"
    "obs-studio"
    "monologue"
    "moonlight-qt"
    "lazydocker"
    "omacut"
    "omacalc"
    "omawrite"

    "localsend"
    "chromium"
    "google-chrome"
    # 4.6 installs these CLI tools as pacman packages.
    "pi-coding-agent"
    "playwright-cli"
    "docker"
    "docker-buildx"
    "docker-compose"
    # Omarchy's Docker firewall rules; it requires docker, so removing docker
    # without it is refused.
    "ufw-docker"
    "gpu-screen-recorder"

    # No longer in Omarchy 4 base (moved to on-demand installs or replaced).
    # Only offered if actually installed — 1.x-3.x upgrades and optional installs.
    "1password"
    "1password-beta"
    "1password-cli"
    "signal-desktop"
    "spotify"
    "typora"
    "claude-code"
    "github-cli"
    "opencode"
    "omarchy-chromium"
    "obsidian-bin"
    "localsend-bin"
    "lazydocker-bin"
    "zoom"
    "dropbox-cli"

    # Terminals from older Omarchy versions (current default is foot).
    # Only offered if actually installed; remove only if you use another terminal.
    "ghostty"
    "alacritty"

    # Uncomment to include in removal list
    # "adwaita-cursors"
    # "alsa-utils"
    # "asdcontrol"
    # "asdcontrol-git"
    # "avahi"
    # "base-devel"
    # "bash-completion"
    # "bat"
    # "bluez"
    # "bluez-tools"
    # "bluez-utils"
    # "bluetui"
    # "bolt"
    # "brightnessctl"
    # "btop"
    # "clang"
    # "cmake"
    # "crun"
    # "cups"
    # "cups-browsed"
    # "cups-filters"
    # "cups-pdf"
    # "cups-pk-helper"
    # "ddcutil"
    # "disktree-bin"
    # "dosfstools"
    # "dotnet-runtime"
    # "dotnet-runtime-9.0"
    # "dua-cli"
    # "dust"
    # "evince"
    # "exfatprogs"
    # "expac"
    # "eza"
    # "fakeroot"
    # "fastfetch"
    # "fcitx5"
    # "fcitx5-chewing"
    # "fcitx5-chinese-addons"
    # "fcitx5-gtk"
    # "fcitx5-hangul"
    # "fcitx5-mozc"
    # "fcitx5-qt"
    # "fcitx5-table-extra"
    # "fd"
    # "ffmpeg"
    # "ffmpegthumbnailer"
    # "folio"
    # "fontconfig"
    # "foot"
    # "fzf"
    # "ghostscript"
    # "git"
    # "gliff"
    # "gnome-calculator"
    # "gnome-disk-utility"
    # "gnome-keyring"
    # "gnome-themes-extra"
    # "greetd"
    # "grim"
    # "gum"
    # "gvfs-mtp"
    # "gvfs-nfs"
    # "gvfs-smb"
    # "herdr"
    # "hypridle"
    # "hyprland"
    # "hyprland-guiutils"
    # "hyprland-preview-share-picker"
    # "hyprlock"
    # "hyprpicker"
    # "hyprsunset"
    # "imagemagick"
    # "impala"
    # "imv"
    # "inetutils"
    # "inotify-tools"
    # "inxi"
    # "iwd"
    # "jq"
    # "kernel-modules-hook"
    # "kmscon"
    # "kvantum-qt5"
    # "lazygit"
    # "less"
    # "libqalculate"
    # "libsecret"
    # "libvips"
    # "libyaml"
    # "llvm"
    # "lua51"
    # "luarocks"
    # "mako"
    # "man-db"
    # "maplemono-nf-cn-basic"
    # "mariadb-libs"
    # "mise"
    # "mise-bin"
    # "mpv"
    # "mpv-mpris"
    # "nautilus"
    # "nautilus-python"
    # "networkmanager"
    # "nodejs"
    # "noto-fonts"
    # "noto-fonts-cjk"
    # "noto-fonts-cjk-vf"
    # "noto-fonts-emoji"
    # "noto-fonts-extra"
    # "nss-mdns"
    # "neovim"
    # "nvim"
    # "omarchy-local-ai"
    # "omarchy-nvim"
    # "omarchy-hyprland-titlebars"
    # "omarchy-power-profiles-daemon"
    # "omarchy-screensaver"
    # "omarchy-splashd"           # Boot and unlock screen.
    # "omarchy-themes-intros"
    # "omarchy-themes-loops"
    # "omarchy-tiny-background"
    # "omarchy-tiny-launcher"
    # "omarchy-tiny-status"
    # "omarchy-walker"
    # "omasnap"
    # "omaview"
    # "owe"
    # "owe-lockfeed"
    # "pacman-contrib"
    # "pamixer"
    # "papers"
    # "plain"
    # "playerctl"
    # "plocate"
    # "plymouth"
    # "podman"
    # "polkit-gnome"
    # "postgresql-libs"
    # "power-profiles-daemon"
    # "python-gobject"
    # "python-poetry-core"
    # "python-terminaltexteffects"
    # "qemu-user-static-binfmt"
    # "qrencode"
    # "qt5-wayland"
    # "qt6-base"
    # "qt6-declarative"
    # "qt6-imageformats"
    # "qt6-multimedia"
    # "qt6-svg"
    # "qt6-wayland"
    # "qtengine"
    # "quickshell"
    # "quickshell-git"
    # "ripgrep"
    # "ruby"
    # "rust"
    # "satty"
    # "sddm"
    # "seatd"
    # "slurp"
    # "socat"
    # "ssh-tpm-agent"             # Keep if using TPM-backed SSH keys.
    # "starship"
    # "superwhisper-bin"
    # "sushi"
    # "sway"
    # "swaybg"
    # "swayosd"
    # "system-config-printer"
    # "tensaku"
    # "terminus-font"
    # "tesseract"
    # "tesseract-data-eng"
    # "tldr"
    # "tmux"
    # "tobi-try"
    # "tree-sitter-cli"
    # "ttf-cascadia-mono-nerd"
    # "ttf-ia-writer"
    # "ttf-jetbrains-mono-nerd"
    # "ttf-jetbrains-mono-nerd-basic"
    # "ttfx"
    # "tzupdate"
    # "udiskie"
    # "udisks2"
    # "ufw"
    # "unzip"
    # "usbguard"
    # "usage"
    # "uv"
    # "uwsm"
    # "vi"
    # "waybar"
    # "wayfreeze"
    # "whois"
    # "wireless-regdb"
    # "wiremix"
    # "wireplumber"
    # "wl-clipboard"
    # "wlroots0.20"
    # "woff2-font-awesome"
    # "wtype"
    # "xdg-desktop-portal-gtk"
    # "xdg-desktop-portal-hyprland"
    # "xdg-terminal-exec"
    # "xdg-user-dirs"
    # "xmlstarlet"
    # "xorg-xrandr"
    # "xorg-xsetroot"
    # "yaru-icon-theme"
    # "yay"
    # "yt-dlp"
    # "zbar"
    # "zoxide"

    # Legacy Omarchy 1.x-3.x base packages (all opt-in).
    # "blueberry"
    # "cargo"
    # "clipse-bin"
    # "curl"
    # "elephant"
    # "elephant-bluetooth"
    # "elephant-calc"
    # "elephant-clipboard"
    # "elephant-desktopapplications"
    # "elephant-files"
    # "elephant-menus"
    # "elephant-providerlist"
    # "elephant-runner"
    # "elephant-symbols"
    # "elephant-todo"
    # "elephant-unicode"
    # "elephant-websearch"
    # "fcitx5-configtool"
    # "gcc14"
    # "hyprland-qtutils"
    # "hyprpolkitagent"
    # "hyprshot"
    # "libreoffice"
    # "makima-bin"
    # "man"
    # "omarchy-lazyvim"
    # "pavucontrol"
    # "ttf-font-awesome"
    # "ttf-jetbrains-mono"
    # "walker"
    # "walker-bin"
    # "wayfreeze-git"
    # "wget"
    # "wl-clip-persist"
    # "wl-screenrec"
    # "wofi"
    # "yq"

    # Architecture/platform additions from Omarchy 4.x (all opt-in).
    # These include boot, firmware, and driver packages: catalogue coverage
    # does not imply safe removal. Keep components required by your hardware.
    # x86_64 only in 4.6.0–4.6.2. Quattro 4c19ecc excludes only Apple Silicon.
    # "omarchy-boot-secure"      # Keep for Secure Boot management.

    # Shared aarch64 defaults.
    # "rtkit"                   # PipeWire realtime scheduling; removal can affect audio.
    # "pipewire-jack"            # Audio routing.
    # "gst-plugin-pipewire"      # GStreamer audio/video capture.
    # "zram-generator"          # Compressed swap setup.

    # Apple Silicon defaults.
    # "omarchy-mac"             # Platform runtime and hardware dependencies.
    # "omarchy-mac-boot"        # Boot integration.
    # "aurora-bless"             # Startup volume selector.
    # "asahi-bless"
    # "avd-fw"
    # "libva-v4l2_request-avd"
    # "widevine"
    # "wf-recorder"

    # Qualcomm (Snapdragon) defaults.
    # "linux-firmware-qcom"
    # "qcom-firmware-extract"
    # "systemd-stub-omarchy"    # ARM boot stub.
    # "systemd-ukify"           # Builds boot images with device trees.
    # "vulkan-freedreno"
    # "pipewire-libcamera"

    # Shared NVIDIA N1x and GB10 defaults.
    # "linux-omarchy-nvidia-open" # Kernel graphics driver.
    # "nvidia-open-dkms"
    # "nvidia-utils"
    # "libva-nvidia-driver"
    # "nvidia-container-toolkit"

    # NVIDIA N1x defaults.
    # "linux-omarchy"           # Kernel; retain a working kernel and boot setup.
    # "linux-omarchy-headers"
    # "pciutils"

    # NVIDIA GB10 defaults (DGX Spark / ASUS Ascent GX10).
    # "rdma-core"
    # "nsight-compute"
    # "nsight-systems"
)

# Webapps
# List from: https://github.com/omacom/omarchy/tree/v4.6.2/applications
# (packaged .desktop files copied to ~/.local/share/applications).
DEFAULT_WEBAPPS=(
    "HEY"
    "Basecamp"
    "WhatsApp"
    "Google Photos"
    "Google Contacts"
    "Google Messages"
    "Google Maps"
    "YouTube"
    "X"
    "Amap"
    "Bilibili"
    "DeepSeek"
    "Netflix"
    "Qwen"
    "Spotify"
    "Weibo"
    "Zoom"
    "Discord"
    "Grok"
    # Offered across releases and regional installs when present.
    "ChatGPT"
    "GitHub"
    "Figma"
    "Fizzy"
    "Omarchy Manual"
)

# TUI desktop launchers shipped alongside the webapps.
DEFAULT_TUIS=("Docker" "Disk Usage" "Activity Monitor" "Herdr" "Cliamp")

# CLI tools
# Sources: v4.5.0 etc/mise/conf.d/omarchy-tools.toml and older install/user/mise.sh.
# Legacy wrappers remain individually removable. 4.5 lazy declarations are a
# separate whole-set opt-out: upstream has no per-default removal API.
DEFAULT_NPM_CLIS=(
    "codex"
    "claude"
    "crush"
    "gemini"
    "gh"
    "copilot"
    "opencode"
    "playwright"
    "playwright-cli"
    "pi"
    "omp"
    "grok"
    "cursor-agent"
    "ghui"
    "hunk"
    "muse"
    # Legacy Hermes wrapper from 4.0.3-4.0.4; requires the upstream read-only
    # --owns contract. 4.0.5+ helpers drop it and retire the wrapper themselves.
    "hermes"
    # Additional Quattro defaults absent from 4.0.4.
    "agy"
    "hey"
    "basecamp"
    "cf"
    "ori"
    "kimi"
    "amp"
    "devin"
    "kiro-cli"
    "dsh"
    "kilo"
    "mcode"
    "commandcode"
    "freebuff"
    "qwen"
)

# Function to check if package is installed
is_package_installed() {
    local package="$1"
    pacman -Qi "$package" &>/dev/null
    return $?
}

# Helpers remove one named launcher. TUIs remain in the same selection section.
launcher_remove_helper() {
    case "$1" in
        "Docker"|"Disk Usage"|"Activity Monitor"|"Herdr"|"Cliamp") printf '%s\n' omarchy-tui-remove ;;
        *) printf '%s\n' omarchy-webapp-remove ;;
    esac
}

# Both legacy wrappers and desktop helpers unlink by a path under HOME.
# A redirected parent can make an apparent personal copy a packaged file.
personal_directory_is_local() {
    local parent root
    root=$(readlink -f -- "$HOME") || return 1
    parent=$(readlink -m -- "$HOME/$1") || return 1
    [[ "$parent" == "$root/$1" ]]
}

# A desktop action can launch a webapp even when the main entry runs a native
# program. Require exactly one main Exec and never execute its contents.
desktop_exec() {
    awk '
        /^\[/ { main = ($0 == "[Desktop Entry]"); if (main) groups++; next }
        main && /^Exec=/ { command = substr($0, 6); entries++ }
        END { if (groups != 1 || entries != 1) exit 1; print command }
    ' "$1"
}

is_webapp_installed() {
    local name="$1" entry url domains
    local desktop_file="$HOME/.local/share/applications/$name.desktop"
    [[ -n "$name" && "$name" != */* && -f "$desktop_file" && ! -L "$desktop_file" ]] || return 1
    personal_directory_is_local .local/share/applications || return 1
    entry=$(desktop_exec "$desktop_file") || return 1
    case "$name" in
        "Activity Monitor") [[ "$entry" == 'omarchy-launch-tui btop' ]]; return ;;
        "Herdr") [[ "$entry" == 'omarchy-launch-terminal-herdr' ]]; return ;;
        "Cliamp") [[ "$entry" == 'xdg-terminal-exec --app-id=TUI.tile -e cliamp' ]]; return ;;
        "Docker")
            # Match the literal terminal variable emitted by older installers.
            # shellcheck disable=SC2016
            case "$entry" in
                'xdg-terminal-exec --app-id=TUI.tile -e omarchy-launch-docker-tui'|\
                'xdg-terminal-exec --app-id=TUI.tile -e lazydocker'|\
                '$TERMINAL --class=TUI.tile -e lazydocker'|\
                'alacritty --class=Docker --title=Docker -e lazydocker') return 0 ;;
            esac
            [[ "$entry" =~ ^(alacritty|ghostty|kitty)' --class TUI.tile -e lazydocker'$ ]]
            return ;;
        "Disk Usage")
            local dust="bash -c 'dust -r; read -n 1 -s'"
            case "$entry" in
                'xdg-terminal-exec --app-id=TUI.float -e bash -c "dua i /"'|\
                "xdg-terminal-exec --app-id=TUI.float -e $dust"|"\$TERMINAL --class=TUI.float -e $dust") return 0 ;;
            esac
            [[ "$entry" =~ ^(alacritty|ghostty|kitty)" --class TUI.float -e $dust"$ ]]
            return ;;
        "HEY") [[ "$entry" == 'omarchy-webapp-handler-hey %u' ]] && return 0 ;;
        "Zoom") [[ "$entry" == 'omarchy-webapp-handler-zoom %u' ]] && return 0 ;;
    esac
    local prefix='chromium --new-window --ozone-platform=wayland --app="'
    local suffix="\" --name=\"$name\" --class=\"$name\""
    local unquoted_suffix="\" --name=$name --class=$name"
    case "$entry" in
        'omarchy-launch-webapp '*)
            url=${entry#'omarchy-launch-webapp '}
            # The installer quotes its single URL. Shipped desktops omit
            # the quotes. Reject embedded quotes, escapes and extra arguments
            # with the same hostname check used for unquoted launchers.
            if [[ "$url" == \"*\" ]]; then
                url=${url:1:-1}
            fi
            ;;
        "$prefix"*"$suffix") url=${entry#"$prefix"}; url=${url%"$suffix"} ;;
        "$prefix"*"$unquoted_suffix")
            [[ "$name" != *[[:space:]]* ]] || return 1
            url=${entry#"$prefix"}
            url=${url%"$unquoted_suffix"} ;;
        *) return 1 ;;
    esac
    domains=$(webapp_domains_for "${name,,}")
    url_matches_domains "$url" "$domains"
}

# Match a single literal URL with an ordinary DNS authority. Credentials,
# secondary arguments and malformed ports cannot identify a shipped launcher.
url_matches_domains() {
    local url="$1" domains="$2" host domain
    local pattern='^https?://([[:alnum:].-]+)(:[0-9]+)?([/?#][^[:space:]"\\]*)?$'
    [[ -n "$domains" && "${url,,}" =~ $pattern ]] || return 1
    [[ "$url" == *[';|`<>$']* ]] && return 1
    host=${BASH_REMATCH[1]}
    local -a names
    IFS='|' read -ra names <<< "$domains"
    for domain in "${names[@]}"; do
        [[ "$host" == "$domain" || "$host" == *."$domain" ]] && return 0
    done
    return 1
}

# Known command/package pairs from Omarchy's mise and legacy npm installers.
# Matching the complete wrapper keeps personal scripts and binaries out of the list.
cli_packages_for() {
    case "$1" in
        codex)          printf '%s\n' codex @openai/codex ;;
        claude)         printf '%s\n' claude ;;
        crush)          printf '%s\n' crush ;;
        gemini)         printf '%s\n' gemini @google/gemini-cli ;;
        gh)             printf '%s\n' gh ;;
        copilot)        printf '%s\n' copilot @github/copilot ;;
        opencode)       printf '%s\n' opencode opencode-ai ;;
        playwright|playwright-cli) printf '%s\n' npm:playwright playwright ;;
        pi)             printf '%s\n' pi @earendil-works/pi-coding-agent @mariozechner/pi-coding-agent ;;
        omp)            printf '%s\n' oh-my-pi github:can1357/oh-my-pi ;;
        grok)           printf '%s\n' grok npm:@xai-official/grok ;;
        cursor-agent)   printf '%s\n' cursor-agent ;;
        ghui)           printf '%s\n' ghui npm:@kitlangton/ghui @kitlangton/ghui ;;
        hunk)           printf '%s\n' hunk aqua:modem-dev/hunk hunkdiff ;;
        agy)            printf '%s\n' antigravity-cli ;;
        hey)            printf '%s\n' hey-cli github:basecamp/hey-cli ;;
        basecamp)       printf '%s\n' basecamp github:basecamp/basecamp-cli ;;
        cf)             printf '%s\n' npm:cf ;;
        ori)            printf '%s\n' ori github:OpenRouterLabs/ori-releases ;;
        muse)           printf '%s\n' muse 'http:muse[url=https://api.meta.ai/muse-launcher.sh,bin=muse,version_list_url=https://api.meta.ai/muse-code/channels/muse-stable,version_json_path=.version]' ;;
        kimi)           printf '%s\n' npm:@moonshot-ai/kimi-code ;;
        amp)            printf '%s\n' amp ;;
        devin)          printf '%s\n' http:devin ;;
        kiro-cli)       printf '%s\n' http:kiro-cli ;;
        dsh)            printf '%s\n' npm:@deepseek-ai/dsh ;;
        kilo)           printf '%s\n' npm:@kilocode/cli ;;
        mcode)          printf '%s\n' npm:@minimax-ai/code ;;
        commandcode)    printf '%s\n' npm:command-code ;;
        freebuff)       printf '%s\n' npm:freebuff ;;
        qwen)           printf '%s\n' qwen ;;
    esac
}

# Print the legacy 3.8.4 npx wrapper without executing any of its contents.
legacy_npx_stub() {
    printf '#!/bin/bash\npackage="%s"\ncommand="%s"\n' "$1" "$2"
    cat <<'STUB'

if ! node_root="$(mise where node@latest 2>/dev/null)"; then
  mise use -g node@latest >/dev/null
  node_root="$(mise where node@latest)"
fi

node_bin="$node_root/bin/node"
npx_bin="$node_root/bin/npx"

ensure_bin_runtime() {
  local bin_path=$1
  local shebang

  IFS= read -r shebang < "$bin_path"

  if [[ $shebang == "#!"*"/bun"* || $shebang == "#!"*"/env bun"* ]]; then
    if omarchy-cmd-missing bun; then
      echo "Installing bun runtime for $package..."
      omarchy-pkg-add bun
      hash -r
    fi
  fi
}

exec_package_bin() {
  local package_bin_path=$1
  shift

  if [[ -n $package_bin_path ]]; then
    ensure_bin_runtime "$package_bin_path"
    PATH="$node_root/bin:$PATH" exec "$package_bin_path" "$@"
  fi
}

# Resolve the package bin inside npx, then run it with node@latest available for node shebangs.
# Some wrappers are aliases, e.g. playwright-cli wraps the playwright bin.
"$node_bin" "$npx_bin" --yes --prefer-online --package "$package" -- true

package_bin_path=$("$node_bin" "$npx_bin" --yes --package "$package" -- which "$package" 2>/dev/null)
exec_package_bin "$package_bin_path" "$@"

# Scoped packages like @openai/codex expose an unscoped bin like codex.
package_bin_path=$("$node_bin" "$npx_bin" --yes --package "$package" -- which "$command" 2>/dev/null)
exec_package_bin "$package_bin_path" "$@"

echo "Could not resolve npm bin for $package / $command" >&2
exit 127
STUB
}

# Function to check if a CLI tool stub is installed.
is_npm_cli_installed() {
    local cmd="$1"
    local stub="$HOME/.local/bin/$cmd"
    [[ "$cmd" != */* && -f "$stub" && -r "$stub" && ! -L "$stub" ]] || return 1

    personal_directory_is_local .local/bin || return 1

    # Hermes has its own upstream ownership contract. --owns only checks the
    # wrapper marker; --remove would also delete its mise environment. From
    # 4.0.5 the wrapper is what lets the pending migration retire that
    # environment, and the helper rejects --owns, so the wrapper is kept.
    if [[ "$cmd" == hermes ]]; then
        command -v omarchy-install-hermes-cli >/dev/null 2>&1 &&
            omarchy-install-hermes-cli --owns >/dev/null 2>&1
        return $?
    fi

    local package quiet bin
    while IFS= read -r package; do
        # 4.0.0 omitted --quiet; later releases include it.
        for quiet in '--quiet ' ''; do
            if cmp -s -- "$stub" <(printf '%s\n' '#!/bin/bash' \
                'export MISE_MINIMUM_RELEASE_AGE=0' \
                "mise use -g ${quiet}\"$package\" || exit 1" \
                "exec mise x \"$package\" -- \"$cmd\" \"\$@\""); then
                return 0
            fi
        done
        # npm package names and the later mise registry keys can identify
        # different programs. Only match tuples shipped by each npx generation.
        case "$cmd:$package" in
            codex:@openai/codex|gemini:@google/gemini-cli|copilot:@github/copilot|opencode:opencode-ai|\
            playwright-cli:playwright|pi:@mariozechner/pi-coding-agent)
                if cmp -s -- "$stub" <(printf '#!/bin/bash\nexec npx --yes %s "$@"\n' "$package") ||
                    cmp -s -- "$stub" <(printf '#!/bin/bash\nexec mise exec node@latest -- npx --yes %s "$@"\n' "$package"); then
                    return 0
                fi
                ;&  # These pairs continued in the longer 3.7+ template.
            pi:@earendil-works/pi-coding-agent|ghui:@kitlangton/ghui)
                cmp -s -- "$stub" <(legacy_npx_stub "$package" "$cmd") && return 0 ;;
        esac
        # The pnpm-era installer delegated to omarchy-npm-run. A personal
        # script that invokes pnpm directly does not establish ownership.
        case "$cmd:$package" in
            codex:@openai/codex|gemini:@google/gemini-cli|copilot:@github/copilot|opencode:opencode-ai|\
            pi:@earendil-works/pi-coding-agent|ghui:@kitlangton/ghui|hunk:hunkdiff|playwright-cli:playwright)
                bin="$cmd"
                [[ "$cmd" == playwright-cli ]] && bin=playwright
                cmp -s -- "$stub" <(printf '#!/bin/bash\nexec omarchy-npm-run "%s" "%s" "%s" "$@"\n' \
                    "$package" "$cmd" "$bin") && return 0 ;;
        esac
    done < <(cli_packages_for "$cmd")
    return 1
}

# Read the upstream declaration contract, never infer ownership from shim paths.
# Keep the complete set (including runtimes and future tools) visible for consent.
get_mise_default_tools() {
    command -v omarchy-mise-default-tools >/dev/null 2>&1 || return 1
    local tools tool
    tools=$(omarchy-mise-default-tools list 2>/dev/null) || return 1
    [[ -n "$tools" ]] || return 1
    while IFS= read -r tool; do
        [[ "$tool" =~ ^[a-zA-Z0-9@][a-zA-Z0-9@:/._+-]*$ ]] || return 1
        omarchy-mise-default-tools declares "$tool" >/dev/null 2>&1 || return 1
    done <<< "$tools"
    printf '%s\n' "$tools"
}

# Only a regular personal miserc may be changed. Refuse redirected parent
# directories too: the upstream helper appends in place and follows symlinks.
mise_defaults_state() {
    local config="${OMARCHY_MISE_CONFIG_PATH:-/etc/mise/conf.d/omarchy-tools.toml}"
    local miserc="$HOME/.config/mise/miserc.toml" resolved user_root
    [[ "$config" == /* && "$config" != *[\"\\$'\n'$'\r']* && -f "$config" ]] || return 1
    [[ ! -L "$miserc" && ( ! -e "$miserc" || ( -f "$miserc" && -r "$miserc" ) ) ]] || return 1
    [[ ! -e "$miserc" || "$(stat -c %h -- "$miserc")" == 1 ]] || return 1
    resolved=$(readlink -m -- "$miserc") || return 1
    user_root=$(readlink -f -- "$HOME") || return 1
    [[ "$resolved" == "$user_root/.config/mise/miserc.toml" ]] || return 1
    printf '%s\n' "$config"
    sha256sum < "$config" || return 1
    if [[ -e "$miserc" ]]; then
        sha256sum < "$miserc" || return 1
    else
        printf 'absent\n'
    fi
}

plan_mise_defaults() {
    MISE_PLAN_READY=false
    PLANNED_MISE_TOOLS=()
    local item tools
    for item in "$@"; do
        [[ "$item" == "$MISE_DEFAULTS_ITEM" ]] || continue
        PLANNED_MISE_STATE=$(mise_defaults_state) || return 1
        tools=$(get_mise_default_tools) || return 1
        readarray -t PLANNED_MISE_TOOLS <<< "$tools"
        MISE_PLAN_READY=true
    done
}

# The supported opt-out ignores only Omarchy's file. It does not block tools in
# personal/project configs, uninstall runtimes, or delete arbitrary shims.
remove_mise_defaults() {
    local state tools
    state=$(mise_defaults_state) || return 1
    tools=$(get_mise_default_tools) || return 1
    if [[ "$MISE_PLAN_READY" != true || "$state" != "$PLANNED_MISE_STATE" ||
        "$tools" != "$(printf '%s\n' "${PLANNED_MISE_TOOLS[@]}")" ]]; then
        gum log --level error "Default CLI tools or configuration changed; review the selection again"
        return 1
    fi
    local config="${OMARCHY_MISE_CONFIG_PATH:-/etc/mise/conf.d/omarchy-tools.toml}"
    local miserc="$HOME/.config/mise/miserc.toml" backup="" expected
    # Do not merge or overwrite a personal ignore list. This is the upstream
    # helper's own boundary, checked before creating any backup or invoking it.
    if [[ -f "$miserc" ]] && grep -q '^[[:space:]]*ignored_config_paths[[:space:]]*=' "$miserc"; then
        gum log --level error "Kept default CLI tools: mise already has a personal ignored_config_paths list"
        return 1
    fi
    mkdir -p -- "$(dirname -- "$miserc")" || return 1
    expected=$(mktemp "$miserc.tmp.XXXXXXXX") || return 1
    if [[ -e "$miserc" ]]; then
        backup=$(mktemp "$miserc.backup.$(date +%Y%m%d_%H%M%S).XXXXXXXX")
        if [[ -z "$backup" ]] || ! cp --preserve=mode -- "$miserc" "$backup" ||
            ! cmp -s -- "$miserc" "$backup"; then
            rm -f -- "$expected"
            return 1
        fi
        gum log --level info "Created backup: $backup"
    fi
    if ! (
        if [[ -n "$backup" ]]; then
            cat -- "$backup" || exit 1
            if [[ -s "$backup" && -n "$(tail -c1 -- "$backup")" ]]; then
                printf '\n' || exit 1
            fi
        fi
        printf 'ignored_config_paths = ["%s"]\n' "$config"
    ) > "$expected" || [[ "$(mise_defaults_state)" != "$state" ]]; then
        rm -f -- "$expected"
        return 1
    fi
    if gum spin --spinner dot --show-error --title "Disabling all Omarchy default CLI tools..." -- \
        env MISE_OFFLINE=1 omarchy-mise-default-tools disable && cmp -s -- "$miserc" "$expected"; then
        rm -f -- "$expected"
        gum log --level info "✓ Disabled Omarchy's default tool declarations; personal/project tools and installed data are kept"
        return 0
    fi
    # Restore only a file with exactly the helper's expected edit. Never clobber
    # an unrelated concurrent edit, even when recovering from reshim failure.
    if [[ ! -L "$miserc" ]] && cmp -s -- "$miserc" "$expected"; then
        if [[ -n "$backup" ]]; then
            if ! cp --preserve=mode -- "$backup" "$expected" || ! mv -f -- "$expected" "$miserc"; then
                gum log --level error "Could not restore mise configuration; restore the backup: $backup"
                rm -f -- "$expected"
                return 1
            fi
        else
            rm -f -- "$miserc" || return 1
        fi
        MISE_OFFLINE=1 mise reshim >/dev/null 2>&1 ||
            gum log --level error "Configuration restored; run mise reshim to repair the tool launchers"
    elif [[ "$(mise_defaults_state)" != "$state" ]]; then
        gum log --level error "Mise configuration changed unexpectedly; review $miserc and backup $backup"
    fi
    rm -f -- "$expected"
    return 1
}

# Function to get list of installed packages from our removal list
get_installed_packages() {
    for app in "${DEFAULT_APPS[@]}"; do
        if is_package_installed "$app"; then
            echo "$app"
        fi
    done
}

# Function to get list of installed webapps from our removal list
get_installed_webapps() {
    for webapp in "${DEFAULT_WEBAPPS[@]}" "${DEFAULT_TUIS[@]}"; do
        if is_webapp_installed "$webapp"; then
            echo "$webapp"
        elif [[ ! -e "$HOME/.local/share/applications/$webapp.desktop" &&
            ! -L "$HOME/.local/share/applications/$webapp.desktop" &&
            -n "$(find_packaged_unbind_keys "$webapp")" ]]; then
            # Omarchy 4 dropped some launcher entries (ChatGPT, Grok) but kept
            # packaged keybinds — still offer those for unbind-only cleanup.
            echo "$webapp"
        fi
    done
}

# Function to get list of installed CLI tools from our removal list
get_installed_npm_clis() {
    for cli in "${DEFAULT_NPM_CLIS[@]}"; do
        if is_npm_cli_installed "$cli"; then
            echo "$cli"
        fi
    done
    if get_mise_default_tools >/dev/null; then
        printf '%s\n' "$MISE_DEFAULTS_ITEM"
    fi
}

# Splits a combined "items + sentinel sections" array into globals.
# Layout: packages, then optional "--webapps--" section, then optional
# "--npmclis--" section. Used by both the selector and the remover.
parse_sections() {
    PARSED_PACKAGES=()
    PARSED_WEBAPPS=()
    PARSED_NPMCLIS=()
    local section="package"
    local item
    for item in "$@"; do
        case "$item" in
            "--webapps--") section="webapp"; continue ;;
            "--npmclis--") section="npmcli"; continue ;;
        esac
        case "$section" in
            package) PARSED_PACKAGES+=("$item") ;;
            webapp)  PARSED_WEBAPPS+=("$item") ;;
            npmcli)  PARSED_NPMCLIS+=("$item") ;;
        esac
    done
}

# Map a webapp name to the URL domain(s) that identify its binding.
webapp_domains_for() {
    case "$1" in
        "amap") echo "amap.com" ;;
        "bilibili") echo "bilibili.com" ;;
        "deepseek") echo "chat.deepseek.com" ;;
        "netflix") echo "netflix.com" ;;
        "qwen") echo "qianwen.com" ;;
        "spotify") echo "open.spotify.com" ;;
        "weibo") echo "weibo.com" ;;
        "hey")             echo "app.hey.com|hey.com" ;;
        "basecamp")        echo "basecamp.com|37signals.com" ;;
        "whatsapp")        echo "web.whatsapp.com|whatsapp.com" ;;
        "google photos")   echo "photos.google.com" ;;
        "google contacts") echo "contacts.google.com" ;;
        "google messages") echo "messages.google.com" ;;
        "chatgpt")         echo "chatgpt.com|chat.openai.com" ;;
        "youtube")         echo "youtube.com|youtu.be" ;;
        "github")          echo "github.com" ;;
        "x")               echo "x.com|twitter.com" ;;
        "figma")           echo "figma.com" ;;
        "discord")         echo "discord.com|discord.gg" ;;
        "fizzy")           echo "app.fizzy.do|fizzy.do" ;;
        "google maps")     echo "maps.google.com" ;;
        "zoom")            echo "zoom.us|zoom.com" ;;
        "grok")            echo "grok.com" ;;
        "omarchy manual")  echo "manuals.omamix.org" ;;
        *)                 echo "" ;;
    esac
}

# Map a package name to newline-delimited commands its keybinding references.
# Keep subcommands intact: removing a Docker plugin must not claim every Docker
# shortcut. Package and command names can differ (1password-cli -> op). Docker
# was bound as lazydocker in Omarchy 4.0.0 and as omarchy-launch-docker-tui
# from 4.0.1 (polkit wrapper after docker-group membership became opt-in).
app_tokens_for() {
    case "$1" in
        1password-beta) printf '%s\n' 1password ;;
        1password-cli)  printf '%s\n' op ;;
        docker)         printf '%s\n' docker lazydocker omarchy-launch-docker-tui ;;
        docker-buildx)  printf '%s\n' docker-buildx 'docker buildx' ;;
        docker-compose) printf '%s\n' docker-compose 'docker compose' ;;
        Docker|lazydocker|lazydocker-bin) printf '%s\n' lazydocker omarchy-launch-docker-tui ;;
        github-cli)     printf '%s\n' gh ;;
        pi-coding-agent) printf '%s\n' pi ;;
        moonlight-qt)   printf '%s\n' moonlight ;;
        obsidian-bin)   printf '%s\n' obsidian ;;
        opencode)       printf '%s\n' opencode omarchy-launch-opencode ;;
        signal-desktop) printf '%s\n' signal signal-desktop ;;
        Herdr)          printf '%s\n' omarchy-launch-terminal-herdr ;;
        herdr)          printf '%s\n' herdr omarchy-launch-terminal-herdr ;;
        *)              printf '%s\n' "$1" ;;
    esac
}

# Short functional descriptions for items with no local metadata.
# Packages use their pacman description instead. Sources and editing guidance:
# docs/item-descriptions.md. The category keeps Grok/grok and HEY/hey apart.
curated_description_for() {
    case "$1:$2" in
        "webapp:Amap") echo "Maps and directions" ;;
        "webapp:Bilibili") echo "Video sharing and streaming" ;;
        "webapp:DeepSeek") echo "AI chat assistant" ;;
        "webapp:Netflix") echo "Film and television streaming" ;;
        "webapp:Qwen") echo "AI chat assistant" ;;
        "webapp:Spotify") echo "Music and podcast streaming" ;;
        "webapp:Weibo") echo "Microblogging and social networking" ;;
        "webapp:Herdr") echo "Persistent terminal workspace" ;;
        "webapp:Activity Monitor") echo "CPU, memory, disk and network monitor" ;;
        "webapp:HEY")             echo "Email and calendar" ;;
        "webapp:Basecamp")        echo "Project management and team collaboration" ;;
        "webapp:WhatsApp")        echo "Messaging and voice/video calls" ;;
        "webapp:Google Photos")   echo "Photo storage, search and editing" ;;
        "webapp:Google Contacts") echo "Address book" ;;
        "webapp:Google Messages") echo "Text messaging" ;;
        "webapp:Google Maps")     echo "Maps and directions" ;;
        "webapp:YouTube")         echo "Video sharing and streaming" ;;
        "webapp:X")               echo "Social network and news" ;;
        "webapp:Zoom")            echo "Video meetings and team chat" ;;
        "webapp:Discord")         echo "Community text, voice and video chat" ;;
        "webapp:Grok")            echo "AI chat assistant" ;;
        "webapp:ChatGPT")         echo "AI chat assistant" ;;
        "webapp:GitHub")          echo "Code hosting and collaboration" ;;
        "webapp:Figma")           echo "Interface design and collaboration" ;;
        "webapp:Fizzy")           echo "Kanban boards" ;;
        "webapp:Omarchy Manual")  echo "Omarchy documentation manual" ;;
        "webapp:Docker")          echo "Docker container management in a terminal" ;;
        "webapp:Disk Usage")      echo "Disk usage viewer" ;;
        "webapp:Cliamp")          echo "Terminal music player" ;;
        "npmcli:codex")           echo "OpenAI coding agent" ;;
        "npmcli:claude")          echo "Anthropic coding agent" ;;
        "npmcli:crush")           echo "Terminal coding agent" ;;
        "npmcli:gemini")          echo "Google coding agent" ;;
        "npmcli:gh")              echo "GitHub command-line interface" ;;
        "npmcli:copilot")         echo "GitHub coding agent" ;;
        "npmcli:opencode")        echo "Open-source coding agent" ;;
        "npmcli:playwright"|"npmcli:playwright-cli")
                                  echo "Browser automation" ;;
        "npmcli:pi")              echo "Terminal coding agent" ;;
        "npmcli:omp")             echo "Coding agent with IDE tools" ;;
        "npmcli:grok")            echo "Grok terminal assistant" ;;
        "npmcli:cursor-agent")    echo "Cursor coding agent" ;;
        "npmcli:ghui")            echo "GitHub pull requests in a terminal" ;;
        "npmcli:hunk")            echo "Terminal diff viewer" ;;
        "npmcli:muse")            echo "Meta coding agent" ;;
        "npmcli:hermes")          echo "Self-hosted AI agent" ;;
        "npmcli:agy")             echo "Google Antigravity terminal companion" ;;
        "npmcli:hey")             echo "HEY command-line interface" ;;
        "npmcli:basecamp")        echo "Basecamp command-line interface" ;;
        "npmcli:cf")              echo "Cloudflare API command-line interface" ;;
        "npmcli:ori")             echo "OpenRouter command-line interface" ;;
        "npmcli:kimi")            echo "Kimi coding agent" ;;
        "npmcli:amp")             echo "Terminal coding agent" ;;
        "npmcli:devin")           echo "Devin coding agent" ;;
        "npmcli:kiro-cli")        echo "Kiro terminal coding agent" ;;
        "npmcli:dsh")             echo "DeepSeek agent profiles and plugins" ;;
        "npmcli:kilo")            echo "Terminal coding agent" ;;
        "npmcli:mcode")           echo "MiniMax coding agent" ;;
        "npmcli:commandcode")     echo "Terminal coding agent" ;;
        "npmcli:freebuff")        echo "Terminal coding agent" ;;
        "npmcli:qwen")            echo "Qwen coding agent" ;;
        "npmcli:node")            echo "JavaScript runtime" ;;
        "npmcli:uv")              echo "Python package and project manager" ;;
        "npmcli:$MISE_DEFAULTS_ITEM") echo "Opt out of all default mise tools, including Node.js and uv" ;;
    esac
}

# Read every offered package's description in one query. LC_ALL=C keeps the
# field labels English whatever language Omarchy is set to. pacman wraps values
# to an exported COLUMNS even into a pipe; COLUMNS=0 turns that off, and any
# indented continuation lines are still joined back on.
load_package_descriptions() {
    PACKAGE_DESCRIPTIONS=()
    [[ $# -gt 0 ]] || return 0
    local line name="" in_description=false
    while IFS= read -r line; do
        if [[ "$line" =~ ^Name[[:space:]]*:[[:space:]](.*)$ ]]; then
            name="${BASH_REMATCH[1]}"
            in_description=false
        elif [[ -n "$name" && "$line" =~ ^Description[[:space:]]*:[[:space:]](.*)$ ]]; then
            PACKAGE_DESCRIPTIONS["$name"]="${BASH_REMATCH[1]}"
            in_description=true
        elif [[ "$in_description" == true && "$line" =~ ^[[:space:]]+([^[:space:]].*)$ ]]; then
            PACKAGE_DESCRIPTIONS["$name"]+=" ${BASH_REMATCH[1]}"
        else
            in_description=false
        fi
    done < <(COLUMNS=0 LC_ALL=C pacman -Qi -- "$@" 2>/dev/null)
}

# Package metadata is shown verbatim: drop control characters (and with them
# any escape sequences) and collapse whitespace. pacman prints None for empty.
clean_description() {
    local -a words
    read -r -a words <<< "${1//[[:cntrl:]]/ }"
    [[ "${words[*]}" == None ]] && return 0
    printf '%s' "${words[*]}"
}

item_description() {
    case "$1" in
        package) clean_description "${PACKAGE_DESCRIPTIONS[$2]:-}" ;;
        *)       clean_description "$(curated_description_for "$1" "$2")" ;;
    esac
}

# An exported COLUMNS wins, so callers and tests can pin the layout width.
terminal_columns() {
    local size columns
    if [[ "${COLUMNS:-}" =~ ^[1-9][0-9]*$ ]]; then
        columns="$COLUMNS"
    elif size=$(stty size < /dev/tty 2>/dev/null) && [[ "${size#* }" =~ ^[1-9][0-9]*$ ]]; then
        columns="${size#* }"
    elif ! columns=$(tput cols 2>/dev/null) || [[ ! "$columns" =~ ^[1-9][0-9]*$ ]]; then
        columns=80
    fi
    printf '%s\n' "$columns"
}

# A line-oriented matcher cannot safely interpret mixed Lua string expressions.
# Decline user-line deletion for ambiguous long-string layouts anywhere in a file.
# Default unbinds can still be prepended without changing that file's own lines.
binding_source_lines() {
    # Keep physical line numbers for personal binding removal. Buffer until EOF
    # so an ambiguous opener anywhere in the file suppresses the entire scan.
    awk '
        {
            if (end_delimiter != "") {
                if (index($0, end_delimiter)) {
                    if (match(substr($0, index($0, end_delimiter) + length(end_delimiter)), /\[=*\[/)) {
                        ambiguous = 1; exit
                    }
                    end_delimiter = ""
                }
            } else if (match($0, /\[=*\[/)) {
                prefix = substr($0, 1, RSTART - 1)
                opener = substr($0, RSTART, RLENGTH)
                rest = substr($0, RSTART + RLENGTH)
                if (prefix !~ /^[[:space:]]*(--|((local[[:space:]]+)?[[:alpha:]_][[:alnum:]_]*[[:space:]]*=[[:space:]]*))?$/ ||
                    $0 ~ /\]=*\]/ || rest ~ /\[=*\[/) {
                    ambiguous = 1; exit
                }
                end_delimiter = "]" substr(opener, 2, length(opener) - 2) "]"
            } else {
                lines[NR] = $0
            }
        }
        END {
            if (ambiguous || end_delimiter != "") exit 1
            for (i = 1; i <= NR; ++i) print lines[i]
        }
    ' "$1"
}

# Match o.cmd_present in Omarchy's Hyprland helpers. It looks for a readable
# file on PATH, including the current directory for an empty component.
hypr_command_present() {
    local directory
    local -a directories
    IFS=: read -ra directories <<< "${PATH-/usr/local/bin:/usr/bin}:"
    for directory in "${directories[@]}"; do
        [[ -r "${directory:-.}/$1" ]] && return 0
    done
    return 1
}

# Match only complete, single-line bindings; never evaluate the user's config.
find_bindings_in_file() {
    local app_name="${1,,}"
    local bindings_file="$2"
    [[ -f "$bindings_file" ]] || return 0

    local domains
    # Native spotify and zoom packages can coexist with Spotify and Zoom webapps.
    domains=""
    if [[ "$1" != spotify && "$1" != zoom ]]; then
        domains=$(webapp_domains_for "$app_name")
    fi
    local -a tokens
    # Preserve the catalogue's case: Docker is a desktop launcher; docker is
    # the engine package. Removing the launcher must not claim engine commands.
    readarray -t tokens < <(app_tokens_for "$1")
    # Accept only literal commands and the optional literal focus field used by
    # Omarchy. An arbitrary tail can change the command ("obsidian" .. suffix),
    # override it with a second dispatcher, or evaluate an unrelated function.
    # Escaped strings and other table fields are left for manual cleanup.
    local literal="(\"[^\"\\\\]*\"|'[^'\\\\]*')"
    local focus="(,[[:space:]]*focus[[:space:]]*=[[:space:]]*(${literal}|true|false)[[:space:]]*)?"
    local lua="^[[:space:]]*o[.]bind[[:space:]]*\([[:space:]]*${literal}[[:space:]]*,[[:space:]]*(${literal}|nil)[[:space:]]*,[[:space:]]*\{[[:space:]]*(launch|tui|omarchy|webapp)[[:space:]]*=[[:space:]]*${literal}[[:space:]]*${focus},?[[:space:]]*\}[[:space:]]*\)[[:space:]]*(--.*)?$"
    local lua_command="^[[:space:]]*o[.]bind[[:space:]]*\([[:space:]]*${literal}[[:space:]]*,[[:space:]]*(${literal}|nil)[[:space:]]*,[[:space:]]*${literal}[[:space:]]*\)[[:space:]]*(--.*)?$"
    local legacy='^[[:space:]]*bind[[:space:]]*=[^,]*,[^,]*,[[:space:]]*exec[[:space:]]*,[[:space:]]*(.*)$'
    local described='^[[:space:]]*bindd[[:space:]]*=[^,]*,[^,]*,[^,]*,[[:space:]]*exec[[:space:]]*,[[:space:]]*(.*)$'
    local focus_webapp="^omarchy-launch-or-focus-webapp[[:space:]]+(${literal}|[[:alnum:]_.+-]+)[[:space:]]+(.+)$"
    local native_focus='^omarchy-launch-or-focus[[:space:]]+([^[:space:]]+)([[:space:]]+"(uwsm-app|uwsm app|omarchy-launch-app) -- ([[:alnum:]_.+-]+)( [-[:alnum:]_=]+)*")?$'
    local docker_guard='^[[:space:]]*if o[.]cmd_present\("lazydocker"\) then[[:space:]]*$'
    local skip_docker=false
    local line action command token matched_line window_class program
    local line_number=0
    while IFS= read -r line || [[ -n "$line" ]]; do
        ((line_number++))
        # In 4.5+ the packaged Docker shortcut exists only with lazydocker.
        # Older defaults and personal shortcuts can be unconditional.
        if [[ "${3:-}" == packaged && "$line" =~ $docker_guard ]]; then
            case "$PACKAGED_DOCKER_ENABLED" in
                false) skip_docker=true ;;
                "") hypr_command_present lazydocker || skip_docker=true ;;
            esac
            continue
        fi
        if [[ "$skip_docker" == true ]]; then
            [[ "$line" =~ ^[[:space:]]*end[[:space:]]*$ ]] && skip_docker=false
            continue
        fi
        matched_line="$line"
        [[ "${3:-}" == line_numbers ]] && matched_line="$line_number"
        action=""
        command=""
        if [[ "$line" =~ $lua ]]; then
            action="${BASH_REMATCH[4]}"
            command="${BASH_REMATCH[5]}"
            command="${command:1:${#command}-2}"
        elif [[ "$line" =~ $lua_command ]]; then
            action=launch
            command="${BASH_REMATCH[4]}"
            command="${command:1:${#command}-2}"
        elif [[ "$line" =~ $legacy || "$line" =~ $described ]]; then
            command="${BASH_REMATCH[1]}"
            # Match the entire legacy invocation, including a quoted display
            # name for launch-or-focus. Never treat a URL in another argument
            # or a chained command as the selected webapp's shortcut.
            case "$command" in
                omarchy-launch-or-focus\ *)
                    [[ "$command" =~ $native_focus ]] || continue
                    window_class=${BASH_REMATCH[1]}
                    program=${BASH_REMATCH[4]}
                    if [[ "$window_class" =~ ^${literal}$ ]]; then
                        window_class="${window_class:1:${#window_class}-2}"
                    fi
                    if [[ "$window_class" == ^*'$' ]]; then
                        window_class="${window_class:1:${#window_class}-2}"
                    fi
                    # Some 3.x bindings use the signal window class to launch
                    # signal-desktop. Keep personal bindings with a different command.
                    [[ -z "$program" || "$program" == "$window_class" ||
                        ( "$window_class" == signal && "$program" == signal-desktop ) ]] || continue
                    command="$window_class"
                    action=launch ;;
                omarchy-launch-webapp\ *) action=webapp; command=${command#* } ;;
                \$webapp=*) action=webapp; command=${command#*=} ;;
                omarchy-launch-or-focus-webapp\ *)
                    [[ "$command" =~ $focus_webapp ]] || continue
                    action=webapp
                    command=${BASH_REMATCH[3]} ;;
            esac
            if [[ "$action" == webapp && "$command" =~ ^${literal}$ ]]; then
                command="${command:1:${#command}-2}"
            fi
        else
            continue
        fi

        # Quattro's o.launch now emits this literal systemd scope wrapper.
        [[ "$action" == launch ]] && command=${command#'omarchy-launch-app -- '}
        # This dispatcher launches native Spotify or its web fallback.
        [[ "$action" == omarchy && "$command" == spotify ]] && continue
        if [[ -n "$domains" ]]; then
            if [[ "$action" == webapp ]] && url_matches_domains "$command" "$domains"; then
                printf '%s\n' "$matched_line"
            fi
        elif [[ "$action" != webapp ]]; then
            # A compound shell command can serve multiple applications.
            [[ "$command" == *[';&|`<>']* || "$command" == *"\$("* ]] && continue
            for token in "${tokens[@]}"; do
                if [[ -n "$action" ]]; then
                    # The omarchy dispatcher adds this prefix itself.
                    [[ "$action" == omarchy ]] && token=${token#omarchy-launch-}
                    if [[ "$command" == "$token" || "$command" == "$token "* ]]; then
                        printf '%s\n' "$matched_line"
                        break
                    fi
                else
                    # Literal command tokens, with the launchers used by legacy Omarchy.
                    local launcher
                    # shellcheck disable=SC2016 # Match the literal legacy $terminal variable.
                    for launcher in 'uwsm-app --' 'uwsm app --' 'omarchy-launch-app --' \
                        'omarchy-launch-tui' 'omarchy-launch-or-focus-tui' '$terminal -e'; do
                        if [[ "$command" == "$launcher $token" || "$command" == "$launcher $token "* ||
                            "$command" == "$launcher \"$token\"" || "$command" == "$launcher \"$token\" "* ||
                            "$command" == "$launcher '$token'" || "$command" == "$launcher '$token' "* ]]; then
                            printf '%s\n' "$matched_line"
                            break 2
                        fi
                    done
                    # Omarchy 3.3.0 bound opencode directly through its helper script.
                    if [[ "$token" == omarchy-launch-opencode &&
                        ( "$command" == "$token" || "$command" == "$token "* ) ]]; then
                        printf '%s\n' "$matched_line"
                        break
                    fi
                fi
            done
        fi
    done < <(binding_source_lines "$bindings_file")
}

find_app_bindings() {
    find_bindings_in_file "$1" "$BINDINGS_FILE"
}

# Packaged app defaults are relevant only to the Lua configuration. Respect
# Omarchy's documented global switches and Remove Preinstalls state marker.
packaged_applications_bindings_file() {
    [[ "$BINDINGS_FILE" == *.lua ]] || return 1
    local root="${OMARCHY_PATH:-/usr/share/omarchy}"
    local candidate="$root/default/hypr/bindings/applications.lua"
    [[ -f "$candidate" ]] || return 1
    local config="$HOME/.config/hypr/hyprland.lua"
    local line config_lines preinstalled="" defaults=""
    local assignment='^[[:space:]]*omarchy_(default|preinstalled)_bindings[[:space:]]*=[[:space:]]*'
    local literal='^(true|false)[[:space:]]*;?[[:space:]]*(--.*)?$'
    local switch value
    if [[ -f "$config" ]]; then
        config_lines=$(binding_source_lines "$config") || return 1
        while IFS= read -r line; do
            [[ "$line" =~ $assignment ]] || continue
            switch="${BASH_REMATCH[1]}"
            value="${line#"${BASH_REMATCH[0]}"}"
            [[ "$value" =~ $literal ]] || return 1
            if [[ "$switch" == default ]]; then
                defaults="${BASH_REMATCH[1]}"
            else
                preinstalled="${BASH_REMATCH[1]}"
            fi
        done <<< "$config_lines"
    fi
    [[ "$defaults" == false || "$preinstalled" == false ]] && return 1
    if [[ "$preinstalled" != true && -f "$HOME/.local/state/omarchy/preinstalls-removed" ]]; then
        return 1
    fi
    printf '%s\n' "$candidate"
}

extract_lua_bind_key() {
    local pattern="^[[:space:]]*o[.]bind[[:space:]]*\([[:space:]]*[\"']([^\"']+)[\"']"
    if [[ "$1" =~ $pattern ]]; then
        printf '%s\n' "${BASH_REMATCH[1]}"
    fi
}

# Only standalone active unbinds count; examples in comments do not.
lua_key_is_unbound() {
    [[ -f "$BINDINGS_FILE" ]] || return 1
    local wanted="${1//[[:space:]]/}"
    local pattern="^hl[.]unbind[[:space:]]*\([[:space:]]*[\"']([^\"']+)[\"'][[:space:]]*\)[[:space:]]*(--.*)?$"
    local line key
    local guard="if o and o.region and o.region() == \"${2:-}\" then "
    while IFS= read -r line; do
        if [[ -n "${2:-}" && "$line" == "$guard"*' end' ]]; then
            line="${line#"$guard"}"
            line="${line% end}"
        fi
        if [[ "$line" =~ $pattern ]]; then
            key="${BASH_REMATCH[1]//[[:space:]]/}"
            [[ "${key^^}" == "${wanted^^}" ]] && return 0
        fi
    done < <(binding_source_lines "$BINDINGS_FILE")
    return 1
}

# Read only the regional module the stock application bindings actually load.
# Its keys can map to different apps after an edition switch. Scope generated
# unbinds to the same region, including when this home is used on an older OS.
find_packaged_unbind_keys() {
    local applications region="" file line key statement
    applications=$(packaged_applications_bindings_file) || return 0
    local -a files=("$applications")
    local loader='require("default.hypr.require_optional").module("default.hypr.bindings.regions." .. o.region())'
    if binding_source_lines "$applications" | sed 's/^[[:space:]]*//; s/[[:space:]]*$//' | grep -Fxq "$loader"; then
        region=$(omarchy-region 2>/dev/null) || region=""
        if [[ "$region" =~ ^(global|[a-z]{2})$ && -f "${applications%/*}/regions/$region.lua" ]]; then
            files+=("${applications%/*}/regions/$region.lua")
        fi
    fi
    for file in "${files[@]}"; do
        local scope=""
        [[ "$file" != "$applications" ]] && scope="$region"
        while IFS= read -r line; do
            key=$(extract_lua_bind_key "$line")
            [[ -n "$key" && "$key" != *\\* && "$key" != *[[:cntrl:]]* ]] || continue
            lua_key_is_unbound "$key" "$scope" && continue
            if [[ "${2:-}" == statements ]]; then
                statement="hl.unbind(\"$key\")"
                if [[ -n "$scope" ]]; then
                    statement="if o and o.region and o.region() == \"$scope\" then $statement end"
                fi
                printf '%s\n' "$statement"
            else
                printf '%s\n' "$key"
            fi
        done < <(find_bindings_in_file "$1" "$file" packaged)
    done
}

item_has_bindings() {
    [[ -n "$(find_app_bindings "$1")$(find_packaged_unbind_keys "$1")" ]]
}

count_item_bindings() {
    local bindings item
    # Packages and launchers can share a key, e.g. lazydocker and Docker.
    bindings=$(for item in "$@"; do
        find_app_bindings "$item"
        find_packaged_unbind_keys "$item"
    done | sort -u)
    if [[ -n "$bindings" ]]; then
        printf '%s\n' "$bindings" | wc -l
    else
        printf '0\n'
    fi
}

# Apply both user-line removal and packaged unbinds in one backed-up replacement.
# Put unbinds BEFORE personal overrides so a replacement on the same key survives.
cleanup_bindings() {
    local -a line_numbers=() unbinds=()
    local original_checksum=""
    if [[ -f "$BINDINGS_FILE" ]]; then
        original_checksum=$(sha256sum < "$BINDINGS_FILE") || return 1
    fi
    local item line
    for item in "$@"; do
        while IFS= read -r line; do
            [[ -n "$line" ]] && line_numbers+=("$line")
        done < <(find_bindings_in_file "$item" "$BINDINGS_FILE" line_numbers)
        while IFS= read -r line; do
            [[ -n "$line" ]] && unbinds+=("$line")
        done < <(find_packaged_unbind_keys "$item" statements)
    done
    [[ ${#line_numbers[@]} -gt 0 || ${#unbinds[@]} -gt 0 ]] || return 0

    local file user_root packaged_root legacy_root
    file=$(readlink -m -- "$BINDINGS_FILE") || return 1
    user_root=$(readlink -f -- "$HOME") || return 1
    packaged_root=$(readlink -m -- "${OMARCHY_PATH:-/usr/share/omarchy}") || return 1
    # Pre-4 installs can keep the upstream checkout in the user's home, even
    # after an upgrade changes OMARCHY_PATH to the system package directory.
    legacy_root=$(readlink -m -- "$HOME/.local/share/omarchy") || return 1
    if [[ "$file" != "$user_root/"* || "$file" == "$packaged_root/"* || "$file" == "$legacy_root/"* ]]; then
        gum log --level error "Refusing to edit bindings outside your personal configuration: $file"
        return 1
    fi
    mkdir -p -- "$(dirname -- "$file")" || return 1
    local temp_file backup_file=""
    temp_file=$(mktemp "${file}.tmp.XXXXXXXX") || return 1
    if [[ -e "$file" ]]; then
        backup_file=$(mktemp "${file}.backup.$(date +%Y%m%d_%H%M%S).XXXXXXXX")
        if [[ -z "$backup_file" ]] || ! cp --preserve=mode -- "$file" "$backup_file" ||
            ! chmod --reference="$file" "$temp_file"; then
            gum log --level error "Could not back up bindings; shortcuts were kept"
            rm -f -- "$temp_file"
            return 1
        fi
        if [[ "$original_checksum" != "$(sha256sum < "$backup_file")" ]]; then
            gum log --level error "Bindings changed during discovery; shortcuts were kept"
            rm -f -- "$temp_file"
            return 1
        fi
        gum log --level info "Created backup: $backup_file"
    fi

    if ! (
        if [[ ${#unbinds[@]} -gt 0 ]]; then
            printf '%s\n' '-- Omarchy Cleaner: disable removed apps before personal overrides.' || exit 1
            printf '%s\n' "${unbinds[@]}" | sort -u || exit 1
            printf '\n' || exit 1
        fi
        if [[ -n "$backup_file" ]]; then
            local line_number=0
            while IFS= read -r line || [[ -n "$line" ]]; do
                ((line_number++))
                local remove=false binding
                for binding in "${line_numbers[@]}"; do
                    [[ "$line_number" == "$binding" ]] && remove=true && break
                done
                if [[ "$remove" == false ]]; then
                    printf '%s\n' "$line" || exit 1
                fi
            done < "$backup_file"
        fi
    ) > "$temp_file"; then
        gum log --level error "Could not write bindings; shortcuts were kept"
        rm -f -- "$temp_file"
        return 1
    fi
    if { [[ -n "$backup_file" ]] && ! cmp -s -- "$file" "$backup_file"; } ||
        { [[ -z "$backup_file" ]] && [[ -e "$file" ]]; }; then
        gum log --level error "Bindings changed during cleanup; shortcuts were kept"
        rm -f -- "$temp_file"
        return 1
    fi
    if ! mv -f -- "$temp_file" "$file"; then
        gum log --level error "Could not replace bindings; shortcuts were kept"
        rm -f -- "$temp_file"
        return 1
    fi
    gum log --level info "✓ Cleaned up keyboard shortcuts"
}

# Run in a command substitution so preview data is local to this picker.
# Only fzf's numeric input index enters the preview command. The displayed
# rows are also the entire search input and the exact values returned.
select_with_previews() {
    local -n rows="$1" item_names="$2" kinds="$3"
    local -x FZF_DEFAULT_OPTS='' FZF_DEFAULT_OPTS_FILE='' BASH_ENV=''
    local version index title description preview
    local hint="Tab select   Enter review   Esc cancel"
    version=$(command fzf --version 2>/dev/null) || return 2
    [[ "$version" =~ ^([0-9]+)\.([0-9]+)\. ]] || return 2
    (( 10#${BASH_REMATCH[1]} > 0 || 10#${BASH_REMATCH[2]} >= 60 )) || return 2

    load_package_descriptions "${PARSED_PACKAGES[@]}"
    for index in "${!rows[@]}"; do
        title=$(clean_description "${rows[index]}")
        description=$(item_description "${kinds[index]}" "${item_names[index]}")
        printf -v preview '\033[1;38;5;39m%s\033[0m\n\n%s' "$title" "${description:-No description available.}"
        local -x "CLEANER_ITEM_$index=$preview"
    done

    # Bash -p ignores inherited functions and shell startup files. Enter
    # must never implicitly select the focused row, even after filtering.
    # shellcheck disable=SC2016 # fzf supplies the count to its child shell.
    printf '%s\n' "${rows[@]}" | command fzf --multi --layout=reverse \
        --height=60% --min-height=14 --border=rounded --prompt='Filter > ' \
        --header="$hint" \
        --color='prompt:51,pointer:39,marker:82,hl:214,hl+:214,header:51' \
        --with-shell='/bin/bash -p -c' --preview='/usr/bin/printenv CLEANER_ITEM_{n}' \
        --preview-window='right,50%,wrap,<40(down,6,wrap)' \
        --bind='double-click:ignore,enter:transform:if [[ $FZF_SELECT_COUNT == [1-9]* ]]; then echo accept; else echo "change-header(Select an item with Tab first)"; fi' \
        --bind="tab:toggle+down+change-header($hint),shift-tab:toggle+up+change-header($hint)"
}

# Both selectors use the same display rows and category mapping.
enhanced_select_packages() {
    local installed_packages=("$@")
    local all_items=()
    local item_types=()
    local display_items=()
    local bindings_found=()
    local selected_items="" selector_status=""
    
    # Split the combined argument list (packages, --webapps--, --npmclis--) into
    # typed items.
    parse_sections "${installed_packages[@]}"
    for item in "${PARSED_PACKAGES[@]}"; do
        all_items+=("$item")
        item_types+=("package")
    done
    for item in "${PARSED_WEBAPPS[@]}"; do
        all_items+=("$item")
        item_types+=("webapp")
    done
    for item in "${PARSED_NPMCLIS[@]}"; do
        all_items+=("$item")
        item_types+=("npmcli")
    done

    # Build display items with type indicators and binding markers
    for i in "${!all_items[@]}"; do
        local prefix=""
        case "${item_types[$i]}" in
            webapp) prefix="🌐 " ;;
            npmcli) prefix="⬢ " ;;
            *)      prefix="📦 " ;;
        esac

        # Check if this item has keyboard bindings (CLI stubs have none)
        local suffix=""
        if [[ "${item_types[$i]}" == webapp ]] && ! is_webapp_installed "${all_items[$i]}"; then
            suffix=" (shortcut only)"
        fi
        local item_bindings=""
        if [[ "${item_types[$i]}" != "npmcli" ]]; then
            if item_has_bindings "${all_items[$i]}"; then
                item_bindings="yes"
            fi
        fi
        if [[ -n "$item_bindings" ]]; then
            bindings_found[i]=1
            display_items+=("${prefix}${all_items[$i]}${suffix} ⌨")
        else
            bindings_found[i]=0
            display_items+=("${prefix}${all_items[$i]}${suffix}")
        fi
    done
    
    # Check if any items have bindings
    local has_bindings=false
    for bf in "${bindings_found[@]}"; do
        [[ $bf -eq 1 ]] && has_bindings=true && break
    done
    
    # Function to display the main interface header
    show_main_header() {
        # Show header with style
        clear
        gum style \
            --foreground 39 \
            --align center \
            "   ____                            __         " \
            "  / __ \____ ___  ____ ___________/ /_  __  __" \
            " / / / / __ \`__ \/ __ \`/ ___/ ___/ __ \/ / / /" \
            "/ /_/ / / / / / / /_/ / /  / /__/ / / / /_/ / " \
            "\____/_/_/_/_/_/\__,_/_/   \___/_/ /_/\__, /  " \
            "      / ____/ /__  ____ _____  ___  _/____/   " \
            "     / /   / / _ \/ __ \`/ __ \/ _ \/ ___/     " \
            "    / /___/ /  __/ /_/ / / / /  __/ /         " \
            "    \____/_/\___/\__,_/_/ /_/\___/_/          "

        echo ""

        gum style \
            --foreground 237 \
            "═════════════════════════════════════════════════"
        
        echo ""
        
        # Show item counts
        local pkg_count=0
        local webapp_count=0
        local npm_count=0
        for type in "${item_types[@]}"; do
            case "$type" in
                package) ((pkg_count++)) ;;
                webapp)  ((webapp_count++)) ;;
                npmcli)  ((npm_count++)) ;;
            esac
        done

        local counts_msg="Found $pkg_count packages and $webapp_count webapps/TUIs"
        if [[ $npm_count -gt 0 ]]; then
            counts_msg="$counts_msg and $npm_count CLI tools"
        fi
        gum style \
            --foreground 214 \
            --bold \
            "$counts_msg"
        
        echo ""
    }
    
    if [[ "${OMARCHY_CLEANER_SELECTOR:-}" != gum ]] && command -v fzf >/dev/null; then
        show_main_header
        gum style --foreground 51 "Select items to remove (⌨ marks optional shortcut cleanup)"
        if selected_items=$(select_with_previews display_items all_items item_types); then
            [[ -n "$selected_items" ]] || return 1
        else
            selector_status=$?
            [[ $selector_status == 130 ]] && return 1
            selected_items=""
        fi
    fi

    while [[ -z "$selected_items" ]]; do
        show_main_header
        if [[ -n "$selector_status" ]]; then
            gum style --foreground 214 "Live preview unavailable. Showing descriptions at review."
        fi
        
        # Show help text for selection
        gum style \
            --foreground 51 \
            --italic \
            "Select items to remove (Tab to select, Enter to review descriptions)"
        
        if [[ "$has_bindings" == true ]]; then
            gum style \
                --foreground 39 \
                --italic \
                "(⌨ = has keyboard shortcuts - you'll be asked about cleanup next)"
        fi
        
        echo ""
        
        if ! selected_items=$(printf '%s\n' "${display_items[@]}" | \
            GUM_FILTER_SELECTED='' gum filter \
                --limit 0 \
                --no-limit \
                --indicator " ▸" \
                --selected-prefix " ✓ " \
                --unselected-prefix "   " \
                --placeholder "Type to filter..." \
                --header "Select items to remove:" \
                --height 15); then
            # The selector was cancelled.
            return 1
        fi
        
        # Check if no items selected
        if [[ -z "$selected_items" ]]; then
            echo ""
            gum style \
                --foreground 214 \
                "No items selected! Please select at least one item."
            echo ""
            echo "Press Enter to try again or Ctrl+C to exit..."
            if [[ -t 0 ]]; then
                read -r </dev/tty
            else
                echo "(Non-interactive mode, retrying...)"
                sleep 1
            fi
        fi
    done
    
    # Parse selected items back to original names
    local selected_packages=()
    local selected_webapps=()
    local selected_npmclis=()

    while IFS= read -r selected_item; do
        # Match the complete display row so equal names in different categories
        # (such as a pacman package and CLI wrapper) stay distinct.
        local clean_item
        # Find matching item in original arrays
        for i in "${!all_items[@]}"; do
            if [[ "${display_items[$i]}" == "$selected_item" ]]; then
                clean_item="${all_items[$i]}"
                case "${item_types[$i]}" in
                    webapp) selected_webapps+=("$clean_item") ;;
                    npmcli) selected_npmclis+=("$clean_item") ;;
                    *)      selected_packages+=("$clean_item") ;;
                esac
                break
            fi
        done
    done <<< "$selected_items"

    # Use newline-delimited strings to preserve items with spaces
    SELECTED_PACKAGES=$(printf '%s\n' "${selected_packages[@]}")
    SELECTED_WEBAPPS=$(printf '%s\n' "${selected_webapps[@]}")
    SELECTED_NPMCLIS=$(printf '%s\n' "${selected_npmclis[@]}")
    return 0
}

# Query the actual recursive removal set without root. Keep diagnostics for
# dependency handling, but only package names belong in the displayed plan.
preview_package_removal() {
    PACKAGE_PREVIEW=()
    PACKAGE_PREVIEW_OUTPUT=$(LC_ALL=C pacman -Rs --print --print-format '%n' -- "$@" 2>&1) || return 1
    local line target found
    while IFS= read -r line; do
        [[ "$line" =~ ^[[:alnum:]@_+][[:alnum:]@._+-]*$ ]] && PACKAGE_PREVIEW+=("$line")
    done <<< "$PACKAGE_PREVIEW_OUTPUT"
    # A successful but incomplete/unrecognized preview must not authorize a
    # blind removal. Pacman's print format includes every explicit target.
    for target in "$@"; do
        found=false
        for line in "${PACKAGE_PREVIEW[@]}"; do
            [[ "$line" == "$target" ]] && found=true && break
        done
        [[ "$found" == true ]] || return 1
    done
    [[ ${#PACKAGE_PREVIEW[@]} -gt 0 ]]
}

# pacman refuses the whole transaction if an installed package outside the
# selection still needs a selected one (ufw-docker needs docker). A dry run,
# which needs no root, names them: keep those and remove the rest. Repeat,
# since a kept package can in turn need others in the selection. Abort on an
# unexplained failure: the user must see a complete plan before confirming.
find_blocked_packages() {
    REMOVABLE_PACKAGES=("$@")
    KEPT_PACKAGES=()
    PLANNED_PACKAGES=()
    PACKAGE_PLAN_READY=false
    declare -gA KEPT_REASONS=()
    local output line package
    while [[ ${#REMOVABLE_PACKAGES[@]} -gt 0 ]]; do
        if preview_package_removal "${REMOVABLE_PACKAGES[@]}"; then
            PLANNED_PACKAGES=("${PACKAGE_PREVIEW[@]}")
            PACKAGE_PLAN_READY=true
            return 0
        fi
        output="$PACKAGE_PREVIEW_OUTPUT"
        local -A blocked=()
        while IFS= read -r line; do
            if [[ "$line" =~ ^::\ removing\ ([^[:space:]]+)\ breaks\ dependency\ .+\ required\ by\ ([^[:space:]]+)$ ]]; then
                package="${BASH_REMATCH[1]}"
                blocked["$package"]=1
                if [[ -n "${KEPT_REASONS[$package]:-}" ]]; then
                    [[ ", ${KEPT_REASONS[$package]}, " == *", ${BASH_REMATCH[2]}, "* ]] ||
                        KEPT_REASONS["$package"]+=", ${BASH_REMATCH[2]}"
                else
                    KEPT_REASONS["$package"]="${BASH_REMATCH[2]}"
                fi
            fi
        done <<< "$output"
        [[ ${#blocked[@]} -gt 0 ]] || return 1
        local -a remaining=()
        for package in "${REMOVABLE_PACKAGES[@]}"; do
            if [[ -n "${blocked[$package]:-}" ]]; then
                KEPT_PACKAGES+=("$package")
            else
                remaining+=("$package")
            fi
        done
        # An unexpected diagnostic may name a package outside our selection.
        # Stop if no selected target was set aside; never repeat the same preview
        # forever or authorize an unreviewed transaction.
        [[ ${#remaining[@]} -lt ${#REMOVABLE_PACKAGES[@]} ]] || return 1
        REMOVABLE_PACKAGES=("${remaining[@]}")
    done
    return 0
}

# A failed or empty rendering must never lead to a destructive prompt.
review_style() {
    local rendered
    # Capturing the row hides the terminal from gum. Keep the palette on a TTY.
    if [[ -t 1 && -z "${NO_COLOR:-}" && "${TERM:-}" != dumb ]]; then
        local -x CLICOLOR_FORCE=1
    fi
    if ! rendered=$(gum style "$@") || [[ -z "${rendered//[[:space:]]/}" ]] ||
        ! printf '%s\n' "$rendered"; then
        printf '%s\n' "Could not display the complete review. Nothing was removed." >&2
        return 1
    fi
}

# Avoid inherited timeouts and custom labels. Only an explicit Yes opts in.
confirm_action() {
    env -u GUM_CONFIRM_TIMEOUT gum confirm --default=false --affirmative=Yes --negative=No "$@"
}

# Selected packages are listed in their own confirmation section. Show the
# rest of pacman's plan explicitly, rather than only a generic dependency warning.
print_additional_package_removals() {
    local package selected explicit
    local additional=()
    for package in "${PLANNED_PACKAGES[@]}"; do
        explicit=false
        for selected in "$@"; do
            [[ "$package" == "$selected" ]] && explicit=true && break
        done
        [[ "$explicit" == false ]] && additional+=("$package")
    done
    [[ ${#additional[@]} -gt 0 ]] || return 0
    review_style --foreground 214 --bold "Additional dependencies to remove (${#additional[@]}):" || return 1
    print_confirmation_items package "${additional[@]}" || return 1
    echo ""
}

print_kept_packages() {
    [[ ${#KEPT_PACKAGES[@]} -gt 0 ]] || return 0
    review_style --foreground 214 --bold "⚠ Kept, needed by other installed packages (${#KEPT_PACKAGES[@]}):" || return 1
    local package reason
    local -a needed_by
    for package in "${KEPT_PACKAGES[@]}"; do
        IFS=',' read -r -a needed_by <<< "${KEPT_REASONS[$package]// /}"
        reason="${needed_by[*]:0:3}"
        reason="${reason// /, }"
        if [[ ${#needed_by[@]} -gt 3 ]]; then
            reason+=" and $((${#needed_by[@]} - 3)) more"
        fi
        review_style --foreground 240 "   • $package (required by $reason)" || return 1
    done
    review_style --foreground 240 --italic "To remove one, also select the packages that need it." || return 1
    echo ""
}

# Keep complete names and descriptions in the confirmation. gum handles Unicode
# and word wrapping; descriptions never enter the fuzzy selector's search text.
print_confirmation_items() {
    local type="$1"
    shift
    local name label description columns
    columns=$(terminal_columns) || return 1
    for name in "$@"; do
        label="$name"
        if [[ "$type" == webapp ]]; then
            if is_webapp_installed "$name"; then
                CONFIRMED_SHORTCUT_ONLY["$name"]=false
            else
                CONFIRMED_SHORTCUT_ONLY["$name"]=true
                label="$name (shortcut only)"
            fi
        fi
        description=$(item_description "$type" "$name") || return 1
        [[ -n "$description" ]] && label+=" — $description"
        review_style --foreground 214 --width "$columns" "   • $label" || return 1
    done
}

# Map declaration keys back to familiar command names for the group preview.
# Unknown future defaults retain their exact key instead of disappearing.
print_mise_default_tools() {
    local cli package tool
    local -A commands=()
    for cli in "${DEFAULT_NPM_CLIS[@]}"; do
        while IFS= read -r package; do
            [[ -n "$package" && -z "${commands[$package]:-}" ]] && commands["$package"]="$cli"
        done < <(cli_packages_for "$cli")
    done
    for tool in "${PLANNED_MISE_TOOLS[@]}"; do
        print_confirmation_items npmcli "${commands[$tool]:-$tool}" || return 1
    done
}

# Compare whole sets because pacman's output order can change. A failed
# verification invalidates the review for the entire mixed selection.
verify_package_plan() {
    local expected current
    if [[ "$PACKAGE_PLAN_READY" != true ]] || ! preview_package_removal "$@" ||
        ! expected=$(printf '%s\n' "${PLANNED_PACKAGES[@]}" | LC_ALL=C sort -u) ||
        ! current=$(printf '%s\n' "${PACKAGE_PREVIEW[@]}" | LC_ALL=C sort -u); then
        gum log --level error "Could not verify the package removal plan. Nothing was removed."
    elif [[ "$expected" != "$current" ]]; then
        gum log --level error "The package removal plan changed. Nothing was removed. Run Cleaner again to review it."
    else
        return 0
    fi
    PACKAGE_PLAN_READY=false
    return 1
}

# Packages are removed together so selected dependencies (e.g. docker-buildx
# and docker) do not prevent each other from being removed in the wrong order.
remove_packages() {
    local packages=("$@")
    REMOVED_PACKAGES=()
    [[ ${#packages[@]} -gt 0 ]] || return 0
    gum style --foreground 39 --bold "📦 Removing ${#packages[@]} package(s)..."
    verify_package_plan "${packages[@]}" || return "${#packages[@]}"
    if ! sudo -n true 2>/dev/null; then
        gum style --foreground 214 "🔐 Administrator privileges required for package removal"
        if ! sudo true; then
            gum log --level error "Failed to obtain sudo privileges; packages were kept"
            return "${#packages[@]}"
        fi
    fi
    # Authentication can take time. Refresh the unprivileged plan even on
    # a cache hit, then refuse another password wait inside the transaction.
    verify_package_plan "${packages[@]}" || return "${#packages[@]}"
    if gum spin --spinner dot --show-error --title "Removing selected packages..." -- \
        sudo -n pacman -Rns --noconfirm -- "${packages[@]}"; then
        REMOVED_PACKAGES=("${packages[@]}")
        gum log --level info "✓ Removed: ${packages[*]}"
        return 0
    fi
    gum log --level error "Package removal failed; their keyboard shortcuts will be kept"
    return "${#packages[@]}"
}

# Webapps and TUIs share the desktop-launcher section of the selector.
remove_webapps() {
    REMOVED_WEBAPPS=()
    SHORTCUT_ONLY_WEBAPPS=()
    local failed=0 current=0 webapp helper helper_path desktop_file duplicate
    local -a remove_command
    for webapp in "$@"; do
        ((current++))
        gum style --foreground 51 "[$current/$#] Processing: $webapp"
        desktop_file="$HOME/.local/share/applications/$webapp.desktop"
        if is_webapp_installed "$webapp"; then
            if [[ "${CONFIRMED_SHORTCUT_ONLY[$webapp]:-}" == true ]]; then
                gum log --level warn "Kept $webapp: a launcher appeared after shortcut-only confirmation"
                ((failed++))
                continue
            fi
            # Newer helpers recursively index desktops by basename and remove the
            # first match. Refuse an ambiguous name before giving it to the helper.
            if ! duplicate=$(find "${desktop_file%/*}" -mindepth 2 -name "$webapp.desktop" -printf x -quit) ||
                [[ -n "$duplicate" ]]; then
                gum log --level warn "Kept $webapp: could not verify a unique launcher path"
                ((failed++))
                continue
            fi
            helper=$(launcher_remove_helper "$webapp")
            helper_path=$(type -P "$helper")
            remove_command=("$helper" "$webapp")
            if [[ -z "$helper_path" ]]; then
                # Early 1.x had web2app shell functions and no named remover.
                # Unlink only the checked historical desktop, preserving icons.
                case "$(desktop_exec "$desktop_file")" in
                    'chromium --new-window --ozone-platform=wayland --app='*|'alacritty --class=Docker --title=Docker -e lazydocker')
                        remove_command=(rm -- "$desktop_file") ;;
                    *)
                        gum log --level error "✗ Kept $webapp: removal helper $helper is not available"
                        ((failed++))
                        continue ;;
                esac
            # Omarchy 2.0.0 splits multiword names. Its helper can remove
            # unrelated desktops for each word in the selected name.
            elif [[ "$webapp" == *" "* ]] && grep -qxF "for APP_NAME in \$APP_NAMES; do" "$helper_path"; then
                remove_command=(rm -- "$desktop_file")
            fi
            # Helpers also delete icons by basename. A redirected icon directory
            # can point to a shared theme, so keep its icons and unlink just the desktop.
            if [[ "${remove_command[0]}" != rm ]] &&
                { ! personal_directory_is_local .local/share/applications/icons ||
                  ! personal_directory_is_local .local/share/icons/hicolor/256x256/apps; }; then
                remove_command=(rm -- "$desktop_file")
            fi
            # The cleaner reports the result itself. On headless sessions the
            # upstream notification can fail after the launcher is already gone.
            if OMARCHY_REMOVE_NOTIFY=false gum spin --spinner dot --show-error --title "Removing $webapp..." -- \
                "${remove_command[@]}" && [[ ! -e "$desktop_file" && ! -L "$desktop_file" ]]; then
                REMOVED_WEBAPPS+=("$webapp")
                gum log --level info "✓ Removed launcher: $webapp"
            else
                gum log --level error "✗ Failed to remove launcher: $webapp"
                ((failed++))
            fi
        elif [[ ! -e "$desktop_file" && ! -L "$desktop_file" && "$REMOVE_BINDINGS" == true &&
            -n "$(find_packaged_unbind_keys "$webapp")" ]]; then
            SHORTCUT_ONLY_WEBAPPS+=("$webapp")
        else
            gum log --level warn "Kept $webapp: launcher changed or shortcut cleanup was not selected"
            ((failed++))
        fi
    done
    return "$failed"
}

# Remove only a recognized stub, never mise installations, caches, or user data.
remove_npm_clis() {
    REMOVED_NPMCLIS=()
    local failed=0 current=0 cli
    for cli in "$@"; do
        ((current++))
        if [[ "$cli" == "$MISE_DEFAULTS_ITEM" ]]; then
            if remove_mise_defaults; then
                REMOVED_NPMCLIS+=("$cli")
            else
                gum log --level error "✗ Could not disable the Omarchy default CLI tools"
                ((failed++))
            fi
            continue
        fi
        gum style --foreground 51 "[$current/$#] Processing CLI wrapper: $cli"
        if is_npm_cli_installed "$cli" &&
            gum spin --spinner dot --show-error --title "Removing $cli wrapper..." -- \
                rm -f -- "$HOME/.local/bin/$cli" &&
            [[ ! -e "$HOME/.local/bin/$cli" && ! -L "$HOME/.local/bin/$cli" ]]; then
            REMOVED_NPMCLIS+=("$cli")
            gum log --level info "✓ Removed CLI wrapper: $cli"
        else
            gum log --level error "✗ Kept $cli: wrapper changed, is unrecognized, or could not be removed"
            ((failed++))
        fi
    done
    return "$failed"
}

# Remove selected items, then clean shortcuts only for successful removals.
remove_items() {
    parse_sections "$@"
    local pkg_array=("${PARSED_PACKAGES[@]}")
    local webapp_array=("${PARSED_WEBAPPS[@]}")
    local npmcli_array=("${PARSED_NPMCLIS[@]}")
    # Packages set aside by find_blocked_packages were selected but not removed.
    local kept=${#KEPT_PACKAGES[@]}
    local total_attempted=$((${#pkg_array[@]} + ${#webapp_array[@]} + ${#npmcli_array[@]} + kept))
    local total_failed=$kept failures=0 binding_failed=false

    # Keep the conditional shortcut visible to removal and cleanup even if
    # pacman removes lazydocker before we process the Docker launcher.
    local PACKAGED_DOCKER_ENABLED=false
    hypr_command_present lazydocker && PACKAGED_DOCKER_ENABLED=true

    remove_packages "${pkg_array[@]}"
    failures=$?
    if [[ $failures -gt 0 && "$PACKAGE_PLAN_READY" != true ]]; then
        return 2
    fi
    total_failed=$((total_failed + failures))
    remove_webapps "${webapp_array[@]}"
    failures=$?
    total_failed=$((total_failed + failures))
    remove_npm_clis "${npmcli_array[@]}"
    failures=$?
    total_failed=$((total_failed + failures))

    if [[ "$REMOVE_BINDINGS" == true ]]; then
        if ! cleanup_bindings "${REMOVED_PACKAGES[@]}" "${REMOVED_WEBAPPS[@]}" "${SHORTCUT_ONLY_WEBAPPS[@]}"; then
            binding_failed=true
            total_failed=$((total_failed + ${#SHORTCUT_ONLY_WEBAPPS[@]}))
            gum log --level error "Keyboard shortcut cleanup failed; see the backup/error above"
        fi
    fi

    local successful_count=$((total_attempted - total_failed))
    local title color background status=0
    local -a summary
    if [[ "$total_failed" -eq 0 && "$binding_failed" == false ]]; then
        title="✅ SUCCESS"; color=82; background=22
        summary=("Completed all $total_attempted selected removal(s).")
    elif [[ "$successful_count" -gt 0 ]]; then
        title="⚠️  PARTIAL SUCCESS"; color=214; background=94; status=1
        summary=("Completed $successful_count of $total_attempted selected removal(s).")
    else
        title="❌ FAILED"; color=196; background=52; status=2
        summary=("Could not complete any selected removals.")
    fi
    if [[ "$kept" -gt 0 ]]; then
        summary+=("Not removed (required by other packages): ${KEPT_PACKAGES[*]}")
    fi
    if [[ "$binding_failed" == true ]]; then
        summary+=("Keyboard shortcut cleanup could not be completed.")
    fi
    gum style --border double --border-foreground "$color" --background "$background" \
        --foreground 15 --bold --padding "1 2" --margin "1" --width 60 --align center \
        "$title" "" "${summary[@]}"
    return "$status"
}

# Use only Bash builtins before rejecting a privileged invocation.
require_regular_user() {
    if [[ "$1" == 0 ]]; then
        printf '%s\n' "Run Omarchy Cleaner as your normal user, without sudo." >&2
        return 1
    fi
}

# Main function
main() {
    require_regular_user "$EUID" || return 1
    clear
    
    # Show ASCII logo
    gum style \
        --foreground 39 \
        "   ____                            __         " \
        "  / __ \____ ___  ____ ___________/ /_  __  __" \
        " / / / / __ \`__ \/ __ \`/ ___/ ___/ __ \/ / / /" \
        "/ /_/ / / / / / / /_/ / /  / /__/ / / / /_/ / " \
        "\____/_/_/_/_/_/\__,_/_/   \___/_/ /_/\__, /  " \
        "      / ____/ /__  ____ _____  ___  _/____/   " \
        "     / /   / / _ \/ __ \`/ __ \/ _ \/ ___/     " \
        "    / /___/ /  __/ /_/ / / / /  __/ /         " \
        "    \____/_/\___/\__,_/_/ /_/\___/_/          "
    
    echo ""
    
    gum style --foreground 240 "Omarchy Cleaner $VERSION"

    # Show scanning message
    gum style --foreground 51 "🔍 Scanning for installed packages, webapps, and CLI tools..."
    echo ""

    # Show spinners while scanning (the actual functions are fast, so we add a small delay for visual feedback)
    gum spin --spinner globe --title "Checking packages..." -- sleep 0.8
    readarray -t installed_packages < <(get_installed_packages)

    gum spin --spinner globe --title "Checking webapps..." -- sleep 0.8
    readarray -t installed_webapps < <(get_installed_webapps)

    gum spin --spinner globe --title "Checking CLI tools..." -- sleep 0.8
    readarray -t installed_npmclis < <(get_installed_npm_clis)

    if [[ ${#installed_packages[@]} -eq 0 ]] && [[ ${#installed_webapps[@]} -eq 0 ]] && [[ ${#installed_npmclis[@]} -eq 0 ]]; then
        echo ""
        gum style \
            --foreground 82 \
            --border rounded \
            --border-foreground 82 \
            --padding "1 2" \
            --margin "1" \
            "✓ System is clean!" \
            "" \
            "No removable packages, webapps, or CLI tools found."
        echo ""
        exit 0
    fi

    # Go directly to selection

    # Combine packages, webapps, and npm CLIs with section separators
    local all_items=()
    all_items+=("${installed_packages[@]}")
    if [[ ${#installed_webapps[@]} -gt 0 ]]; then
        all_items+=("--webapps--")
        all_items+=("${installed_webapps[@]}")
    fi
    if [[ ${#installed_npmclis[@]} -gt 0 ]]; then
        all_items+=("--npmclis--")
        all_items+=("${installed_npmclis[@]}")
    fi
    
    # Use enhanced selection menu
    enhanced_select_packages "${all_items[@]}"
    local result=$?
    
    if [[ $result -ne 0 ]]; then
        clear
        echo ""
        gum log --level info "Operation cancelled"
        exit 0
    fi
    
    # The function will set global variables with selected items
    local selected_package_lines="$SELECTED_PACKAGES"
    local selected_webapp_lines="$SELECTED_WEBAPPS"
    local selected_npmcli_lines="$SELECTED_NPMCLIS"

    # Convert to arrays properly - these are newline-delimited strings from the
    # selection function (newline-delimited to preserve names with spaces)
    local packages_array=()
    local webapps_array=()
    local npmclis_array=()

    if [[ -n "$selected_package_lines" ]]; then
        readarray -t packages_array <<< "$selected_package_lines"
    fi

    if [[ -n "$selected_webapp_lines" ]]; then
        readarray -t webapps_array <<< "$selected_webapp_lines"
    fi

    if [[ -n "$selected_npmcli_lines" ]]; then
        readarray -t npmclis_array <<< "$selected_npmcli_lines"
    fi

    if ! plan_mise_defaults "${npmclis_array[@]}"; then
        gum log --level error "Could not preview default CLI opt-out; nothing was removed"
        return 1
    fi

    # Before shortcut and removal prompts, set aside packages that installed
    # packages outside the selection still need; pacman would refuse them all.
    KEPT_PACKAGES=()
    PLANNED_PACKAGES=()
    PACKAGE_PLAN_READY=false
    if [[ ${#packages_array[@]} -gt 0 ]]; then
        if ! find_blocked_packages "${packages_array[@]}"; then
            gum log --level error "Could not preview package removal; nothing was removed"
            gum log --level error "$(clean_description "$PACKAGE_PREVIEW_OUTPUT")"
            return 1
        fi
        packages_array=("${REMOVABLE_PACKAGES[@]}")
    fi
    
    # Check if any selected items have keyboard shortcuts (user file and/or
    # packaged Omarchy 4 defaults).
    local total_bindings
    total_bindings=$(count_item_bindings "${packages_array[@]}" "${webapps_array[@]}")
    if [[ $total_bindings -gt 0 ]]; then
        clear
        
        review_style \
            --border double \
            --border-foreground 51 \
            --padding "1 2" \
            --width 60 \
            --align center \
            "⌨  KEYBOARD SHORTCUTS DETECTED" || return 1
        
        echo ""
        
        review_style \
            --foreground 51 \
            --bold \
            "Found $total_bindings keyboard shortcut(s) for the selected items:" || return 1
        
        echo ""
        
        # Show items with bindings
        for pkg in "${packages_array[@]}"; do
            if item_has_bindings "$pkg"; then
                review_style \
                    --foreground 214 \
                    "📦 $pkg" || return 1
            fi
        done
        
        for webapp in "${webapps_array[@]}"; do
            if item_has_bindings "$webapp"; then
                review_style \
                    --foreground 214 \
                    "🌐 $webapp" || return 1
            fi
        done
        
        echo ""
        
        local bindings_target="${BINDINGS_FILE/#$HOME/\~}"

        review_style \
            --foreground 51 \
            --italic \
            "Do you want to remove their keyboard shortcuts from ${bindings_target}?" || return 1
        
        review_style \
            --foreground 240 \
            --italic \
            "(A backup will be created before making changes)" || return 1
        
        echo ""
        
        if confirm_action "Remove keyboard shortcuts?"; then
            REMOVE_BINDINGS=true
            review_style \
                --foreground 82 \
                "✓ Keyboard shortcuts will be removed" || return 1
        else
            REMOVE_BINDINGS=false
            review_style \
                --foreground 214 \
                "✓ Keyboard shortcuts will be kept" || return 1
        fi
        
        echo ""
        review_style \
            --foreground 240 \
            --italic \
            "Press Enter to continue..." || return 1
        read -r </dev/tty
    fi
    
    # A shortcut-only item has no launcher to remove if cleanup was declined.
    if [[ "$REMOVE_BINDINGS" != true ]]; then
        local kept_webapps=()
        for webapp in "${webapps_array[@]}"; do
            if is_webapp_installed "$webapp"; then
                kept_webapps+=("$webapp")
            else
                gum log --level info "Skipped $webapp (shortcut cleanup was declined)"
            fi
        done
        webapps_array=("${kept_webapps[@]}")
    fi
    if [[ $((${#packages_array[@]} + ${#webapps_array[@]} + ${#npmclis_array[@]})) -eq 0 ]]; then
        if [[ ${#KEPT_PACKAGES[@]} -gt 0 ]]; then
            echo ""
            print_kept_packages
            gum log --level warn "Nothing was removed"
            return 1
        fi
        gum log --level info "No removals selected"
        return 0
    fi

    # Create combined array for removal function
    local items_to_remove=()
    items_to_remove+=("${packages_array[@]}")
    if [[ ${#webapps_array[@]} -gt 0 ]]; then
        items_to_remove+=("--webapps--")
        items_to_remove+=("${webapps_array[@]}")
    fi
    if [[ ${#npmclis_array[@]} -gt 0 ]]; then
        items_to_remove+=("--npmclis--")
        items_to_remove+=("${npmclis_array[@]}")
    fi

    # Final confirmation
    load_package_descriptions "${PLANNED_PACKAGES[@]}"
    clear

    # Build confirmation content using separate lines
    local total_count=$((${#packages_array[@]} + ${#webapps_array[@]} + ${#npmclis_array[@]}))
    
    # Show confirmation header
    review_style \
        --border double \
        --border-foreground 196 \
        --background 52 \
        --foreground 15 \
        --bold \
        --padding "1 2" \
        --margin "1" \
        --width 60 \
        --align center \
        "CONFIRMATION REQUIRED" || return 1
    
    echo ""
    
    review_style \
        --bold \
        "Ready to remove $total_count item(s):" || return 1
    
    echo ""
    
    # Show packages if any
    if [[ ${#packages_array[@]} -gt 0 ]]; then
        review_style \
            --foreground 39 \
            --bold \
            "📦 Packages (${#packages_array[@]}):" || return 1
        
        print_confirmation_items package "${packages_array[@]}" || return 1
        echo ""
        print_additional_package_removals "${packages_array[@]}" || return 1
    fi
    print_kept_packages || return 1
    
    # Show webapps if any
    if [[ ${#webapps_array[@]} -gt 0 ]]; then
        review_style \
            --foreground 39 \
            --bold \
            "🌐 Webapps / TUIs (${#webapps_array[@]}):" || return 1

        print_confirmation_items webapp "${webapps_array[@]}" || return 1
        echo ""
    fi

    # Show CLI tools if any
    if [[ ${#npmclis_array[@]} -gt 0 ]]; then
        review_style \
            --foreground 39 \
            --bold \
            "⬢ CLI tools (${#npmclis_array[@]}):" || return 1

        print_confirmation_items npmcli "${npmclis_array[@]}" || return 1
        if [[ "$MISE_PLAN_READY" == true ]]; then
            review_style --foreground 214 --bold "Opt out of ALL these Omarchy defaults (including runtimes):" || return 1
            print_mise_default_tools || return 1
            review_style --foreground 214 "Individual lazy defaults cannot be removed separately." || return 1
            review_style --foreground 240 "Personal/project declarations, installed tools and caches are kept." || return 1
        fi
        echo ""
    fi

    if [[ ${#packages_array[@]} -gt 0 ]]; then
        review_style --foreground 240 --italic "Pacman also removes unused dependencies and package backup configs." || return 1
    fi
    if [[ ${#npmclis_array[@]} -gt 0 ]]; then
        review_style --foreground 240 --italic "Individual CLI entries delete legacy wrappers only; lazy defaults stay unless the whole group is selected." || return 1
    fi

    # Show keyboard shortcuts info if applicable
    if [[ "$REMOVE_BINDINGS" == true ]]; then
        total_bindings=$(count_item_bindings "${packages_array[@]}" "${webapps_array[@]}")

        if [[ $total_bindings -gt 0 ]]; then
            review_style \
                --foreground 51 \
                --bold \
                "⌨  Also removing $total_bindings keyboard shortcut(s)" || return 1
            echo ""
        fi
    fi
    
    echo ""
    
    # Show confirmation prompt with integrated warning
    review_style --foreground 214 --bold "Proceed with removal? (This action cannot be undone!)" || return 1
    echo ""
    
    if confirm_action; then
        clear
        remove_items "${items_to_remove[@]}"
        local removal_status=$?
        echo ""
        gum style --foreground 240 "Press Enter to exit..."
        read -r </dev/tty
        return "$removal_status"
    else
        echo ""
        gum log --level info "Operation cancelled"
    fi
}

# Sourcing defines functions for regression checks. An empty BASH_SOURCE is the
# supported curl | bash entry point and must still run main.
if [[ -z "${BASH_SOURCE[0]}" || "${BASH_SOURCE[0]}" == "$0" ]]; then
    trap 'echo ""; gum log --level info "Operation cancelled"; exit 1' INT
    main "$@"
fi
