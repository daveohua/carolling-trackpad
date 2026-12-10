#!/bin/sh
# Package setup, source, and a playback demo into a single shell script for SSH delivery.
set -eu

usage() {
    printf 'Usage: %s demo.wav [--formants | --sweet-spot]\n       %s demo.notes --notes [comparison.wav]\n       %s CAROL_DIRECTORY --jukebox\n' "$0" "$0" "$0" >&2
    exit 64
}
[ "$#" -ge 1 ] && [ "$#" -le 3 ] || usage
mode=${2-}
case "$mode" in
    ''|--formants|--sweet-spot) [ "$#" -le 2 ] || usage ;;
    --jukebox) [ "$#" -eq 2 ] || usage ;;
    --notes)
        name=$(basename -- "$1" .notes)
        case "$name" in ''|*[!a-zA-Z0-9_-]*) usage ;; esac ;;
    *) usage ;;
esac
src=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp "$src/setup.sh" "$src/build.sh" "$src/nospeaker.swift" "$tmp/"
if [ "$mode" = --jukebox ]; then
    mkdir "$tmp/carols"
    for carol in silent-night jingle-bells have-yourself; do
        cp "$1/$carol.notes" "$tmp/carols/"
    done
    tar -czf "$tmp/bundle.tar.gz" -C "$tmp" setup.sh build.sh nospeaker.swift carols
elif [ "$mode" = --notes ]; then
    cp "$1" "$tmp/demo.notes"
    if [ "$#" -eq 3 ]; then
        cp "$3" "$tmp/compare.wav"
        tar -czf "$tmp/bundle.tar.gz" -C "$tmp" setup.sh build.sh nospeaker.swift demo.notes compare.wav
    else
        tar -czf "$tmp/bundle.tar.gz" -C "$tmp" setup.sh build.sh nospeaker.swift demo.notes
    fi
else
    cp "$1" "$tmp/demo.wav"
    tar -czf "$tmp/bundle.tar.gz" -C "$tmp" setup.sh build.sh nospeaker.swift demo.wav
fi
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
share="$prefix/share/nospeaker/carols"
sh "$tmp/setup.sh"
mkdir -p "$share"
cp "$tmp/carols/"*.notes "$share/"
rm -rf "$tmp"
trap - EXIT
case "${1-}" in
    --carol)
        [ "$#" -ge 2 ] || { echo 'Use --carol ID (see --list-carols).' >&2; exit 64; }
        carol=$2; shift 2
        set -- --carol "$carol" --library "$share" "$@" ;;
    --list-carols) exec "$prefix/bin/nospeaker" "$@" ;;
    *) set -- --jukebox --library "$share" "$@" ;;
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
