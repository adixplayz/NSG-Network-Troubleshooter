#!/usr/bin/env bash
# NSG Network Troubleshooter — Linux/macOS launcher
# Checks for Python 3 and runs the tool, or guides installation.

set -e

MIN_PYTHON="3.8"

check_python() {
    for cmd in python3 python; do
        if command -v "$cmd" &>/dev/null; then
            version=$("$cmd" -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>/dev/null)
            if [ -n "$version" ]; then
                major=$(echo "$version" | cut -d. -f1)
                minor=$(echo "$version" | cut -d. -f2)
                if [ "$major" -ge 3 ] && [ "$minor" -ge 8 ]; then
                    echo "$cmd"
                    return 0
                fi
            fi
        fi
    done
    return 1
}

install_instructions() {
    echo ""
    echo "============================================"
    echo "  Python 3.8+ is required but not installed"
    echo "============================================"
    echo ""

    if [ -f /etc/os-release ]; then
        . /etc/os-release
        case "$ID" in
            ubuntu|debian)
                echo "Install with:"
                echo "  sudo apt update && sudo apt install -y python3"
                ;;
            centos|rhel|fedora)
                echo "Install with:"
                echo "  sudo dnf install -y python3"
                echo "  # or: sudo yum install -y python3"
                ;;
            arch|manjaro)
                echo "Install with:"
                echo "  sudo pacman -S python"
                ;;
            opensuse*|sles)
                echo "Install with:"
                echo "  sudo zypper install -y python3"
                ;;
            alpine)
                echo "Install with:"
                echo "  sudo apk add python3"
                ;;
            *)
                echo "Install Python 3 using your distribution's package manager."
                ;;
        esac
    elif [[ "$(uname)" == "Darwin" ]]; then
        echo "Install with Homebrew:"
        echo "  brew install python3"
        echo ""
        echo "Or download from: https://www.python.org/downloads/"
    else
        echo "Install Python 3.8+ from: https://www.python.org/downloads/"
    fi
    echo ""
}

PYTHON_CMD=$(check_python) || {
    install_instructions
    exit 1
}

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
"$PYTHON_CMD" -m nsg_troubleshooter "$@"
