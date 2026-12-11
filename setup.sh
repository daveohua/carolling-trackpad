#!/bin/sh
# Build and install the fork and its bundled carol scores.
set -eu

fail() {
    printf 'nospeaker: %s\n' "$1" >&2
    exit 1
}

repo=
ref=main
while [ "$#" -gt 0 ]; do
    case "$1" in
        --repo|--ref)
            [ "$#" -ge 2 ] || fail "$1 needs a value."
            case "$1" in --repo) repo=$2 ;; --ref) ref=$2 ;; esac
            shift 2 ;;
        --) shift; break ;;
        -h|--help)
            echo 'Usage: setup.sh [--repo GIT_URL [--ref BRANCH_OR_TAG]] [-- NOSPEAKER_ARGS...]'
            exit 0 ;;
        *) fail "Unknown setup option $1. Pass nospeaker options after --." ;;
    esac
done

platform=$(uname -s)
case "$platform" in
    Darwin) ;;
    Linux) command -v swiftc >/dev/null 2>&1 || fail 'Install Swift 5.7 or newer from https://www.swift.org/install/ and put swiftc on PATH.' ;;
    *) fail 'Setup supports macOS (playback) or Linux (dry-run only).' ;;
esac

tmp=$(mktemp -d)
staged=
trap 'rm -rf "$tmp"; if [ -n "$staged" ]; then rm -f "$staged"; fi' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
src="$tmp/src"
if [ -n "$repo" ]; then
    git clone --depth 1 --branch "$ref" -- "$repo" "$src"
    local_src=$src
else
    local_src=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
    [ -f "$local_src/nospeaker.swift" ] && [ -f "$local_src/build.sh" ] || \
        fail 'Run setup.sh from this checkout, or pass --repo GIT_URL when piping it to sh.'
    mkdir -p "$src"
    cp "$local_src/nospeaker.swift" "$local_src/build.sh" "$src/"
fi

if [ "$platform" = Darwin ]; then
    sh "$src/build.sh"
else
    echo 'Building nospeaker for Linux (waveform analysis only)…'
    swiftc -O "$src/nospeaker.swift" -o "$src/nospeaker"
fi

prefix=${PREFIX:-$HOME/.local}
dest="$prefix/bin"
share="$prefix/share/nospeaker"
mkdir -p "$dest"
for carol in silent-night jingle-bells; do
    score="$local_src/carols/$carol.notes"
    [ -f "$score" ] || continue
    mkdir -p "$share/carols"
    install -m 644 "$score" "$share/carols/"
done
if [ -d "$share/carols" ] && [ -f "$local_src/carols/SCORES.md" ]; then
    install -m 644 "$local_src/carols/SCORES.md" "$share/carols/"
fi
if [ -f "$local_src/LICENSE" ]; then
    mkdir -p "$share"
    install -m 644 "$local_src/LICENSE" "$share/"
fi
staged=$(mktemp "$dest/.nospeaker.XXXXXX")
install -m 755 "$src/nospeaker" "$staged"
mv -f "$staged" "$dest/nospeaker"
staged=
rm -rf "$tmp"
trap - EXIT
printf 'Installed %s\n' "$dest/nospeaker"

if [ "$#" -gt 0 ]; then
    # As in play.sh, restore the keyboard if the installer itself was piped into sh.
    if ( : </dev/tty ) 2>/dev/null; then
        "$dest/nospeaker" "$@" </dev/tty
    else
        "$dest/nospeaker" "$@"
    fi
fi
