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

if [[ ! -s "$repo_dir/code.py" || ! -s "$repo_dir/games/pacman.py" ]]; then
    echo "Deployment requires non-empty code.py and games/pacman.py." >&2
    exit 1
fi

for directory in games hardware lib assets; do
    if [[ ! -d "$repo_dir/$directory" ]]; then
        echo "Missing project directory: $directory" >&2
        exit 1
    fi
done

/usr/bin/rsync "${options[@]}" \
    "$repo_dir/games" "$repo_dir/hardware" "$repo_dir/lib" "$repo_dir/assets" \
    "$repo_dir/LICENSE-pac-wio" "$drive/"
/usr/bin/rsync "${options[@]}" "$repo_dir/code.py" "$drive/"
