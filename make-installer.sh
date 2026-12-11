#!/bin/sh
# Package setup, source, and a playback demo into a single shell script for SSH delivery.
set -eu

usage() {
    printf 'Usage: %s --jukebox\n       %s CAROL_DIRECTORY --jukebox\n       %s demo.wav [--formants | --sweet-spot]\n       %s demo.notes --notes [comparison.wav]\n' "$0" "$0" "$0" "$0" >&2
    exit 64
}
src=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
[ "$#" -ge 1 ] && [ "$#" -le 3 ] || usage
if [ "$1" = --jukebox ]; then
    [ "$#" -eq 1 ] || usage
    set -- "$src/carols" --jukebox
fi
mode=${2-}
case "$mode" in
    ''|--formants|--sweet-spot) [ "$#" -le 2 ] || usage ;;
    --jukebox) [ "$#" -eq 2 ] || usage ;;
    --notes)
        name=$(basename -- "$1" .notes)
        case "$name" in ''|*[!a-zA-Z0-9_-]*) usage ;; esac ;;
    *) usage ;;
esac
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp "$src/setup.sh" "$src/build.sh" "$src/nospeaker.swift" "$src/LICENSE" "$tmp/"
if [ "$mode" = --jukebox ]; then
    mkdir "$tmp/carols"
    for carol in silent-night jingle-bells; do
        cp "$1/$carol.notes" "$tmp/carols/"
    done
    if [ "$1" != "$src/carols" ] && [ -f "$1/have-yourself.notes" ]; then
        cp "$1/have-yourself.notes" "$tmp/carols/"
    fi
    cp "$src/carols/SCORES.md" "$tmp/carols/"
    set -- carols
elif [ "$mode" = --notes ]; then
    cp "$1" "$tmp/demo.notes"
    if [ "$#" -eq 3 ]; then
        cp "$3" "$tmp/compare.wav"
        set -- demo.notes compare.wav
    else
        set -- demo.notes
    fi
else
    cp "$1" "$tmp/demo.wav"
    set -- demo.wav
fi
tar -czf "$tmp/bundle.tar.gz" -C "$tmp" setup.sh build.sh nospeaker.swift LICENSE "$@"
base64 < "$tmp/bundle.tar.gz" | fold -w 76 > "$tmp/bundle.b64"

cat <<'HEADER'
#!/bin/sh
set -eu
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
platform=$(uname -s)
case "$platform" in
    Darwin) decoder=-D ;;
    Linux) decoder=-d ;;
    *) printf '%s\n' 'nospeaker: supported platforms are macOS and Linux.' >&2; exit 1 ;;
esac
base64 "$decoder" > "$tmp/bundle.tar.gz" <<'NOSPEAKER_BUNDLE'
HEADER
cat "$tmp/bundle.b64"
cat <<'FOOTER'
NOSPEAKER_BUNDLE
tar -xzf "$tmp/bundle.tar.gz" -C "$tmp"
FOOTER
if [ "$mode" = --jukebox ]; then
    cat <<'JUKEBOX'
prefix=${PREFIX:-$HOME/.local}
sh "$tmp/setup.sh"
rm -rf "$tmp"
trap - EXIT
case "${1-}" in
    --install-only) [ "$#" -eq 1 ] || exit 64; exit 0 ;;
    --list-carols) exec "$prefix/bin/nospeaker" "$@" ;;
    --jukebox|--carol) ;;
    *) set -- --jukebox "$@" ;;
esac
if [ "$platform" = Linux ]; then
    case " $* " in *' --dry-run '*) ;; *) set -- "$@" --dry-run ;; esac
fi
if [ "$1" = --jukebox ] && ( : </dev/tty ) 2>/dev/null; then
    exec "$prefix/bin/nospeaker" "$@" </dev/tty
fi
exec "$prefix/bin/nospeaker" "$@"
JUKEBOX
    exit 0
fi
printf '%s\n' 'if [ "$#" -eq 0 ]; then'
if [ "$mode" = --notes ]; then
    printf '    name=%s\n' "$name"
    cat <<'NOTES'
    share="${PREFIX:-$HOME/.local}/share/nospeaker"
    mkdir -p "$share"
    cp "$tmp/demo.notes" "$share/$name.notes"
    if [ -f "$tmp/compare.wav" ]; then cp "$tmp/compare.wav" "$share/$name-la.wav"; fi
    set -- --notes "$share/$name.notes"
NOTES
else
    printf '    set -- --waveform "$tmp/demo.wav"%s\n' "${mode:+ $mode}"
fi
cat <<'FOOTER'
    if [ "$platform" = Linux ]; then set -- "$@" --dry-run; fi
fi
sh "$tmp/setup.sh" -- "$@"
FOOTER
