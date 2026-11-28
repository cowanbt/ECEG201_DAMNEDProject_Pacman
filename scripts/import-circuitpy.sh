#!/bin/bash
set -euo pipefail

repo_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
drive="/Volumes/CIRCUITPY"
options=(-rc --itemize-changes --exclude='.*' --exclude='__pycache__' --exclude='*.pyc')

case "${1:-}" in
    "") ;;
    --dry-run) options+=(--dry-run) ;;
    *) echo "Usage: $0 [--dry-run]" >&2; exit 2 ;;
esac

if ! /sbin/mount | /usr/bin/grep -F ' on /Volumes/CIRCUITPY (' >/dev/null ||
   [[ ! -f "$drive/boot_out.txt" ]]; then
    echo "Connect the board and make sure CIRCUITPY is mounted." >&2
    exit 1
fi

sources=()
for path in code.py games hardware lib assets LICENSE-pac-wio; do
    if [[ -e "$drive/$path" ]]; then
        sources+=("$drive/$path")
    fi
done

if [[ ${#sources[@]} -eq 0 ]]; then
    echo "No Pac-Man project files found on CIRCUITPY." >&2
    exit 1
fi

/usr/bin/rsync "${options[@]}" "${sources[@]}" "$repo_dir/"
