#!/bin/sh
# Package setup, source, and a demo WAV into a single shell script for SSH delivery.
# Usage: ./make-installer.sh demo.wav [--formants | --sweet-spot] > build/install-demo.sh
set -eu

usage() { printf 'Usage: %s demo.wav [--formants | --sweet-spot]\n' "$0" >&2; exit 64; }
[ "$#" -ge 1 ] && [ "$#" -le 2 ] || usage
mode=${2-}
case "$mode" in ''|--formants|--sweet-spot) ;; *) usage ;; esac
src=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp "$src/setup.sh" "$src/build.sh" "$src/nospeaker.swift" "$tmp/"
cp "$1" "$tmp/demo.wav"
tar -czf "$tmp/bundle.tar.gz" -C "$tmp" setup.sh build.sh nospeaker.swift demo.wav
base64 < "$tmp/bundle.tar.gz" | fold -w 76 > "$tmp/bundle.b64"

cat <<'HEADER'
#!/bin/sh
set -eu
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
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
if [ "$#" -eq 0 ]; then
FOOTER
printf '    set -- --waveform "$tmp/demo.wav"%s\n' "${mode:+ $mode}"
cat <<'FOOTER'
    if [ "$platform" = Linux ]; then set -- "$@" --dry-run; fi
fi
sh "$tmp/setup.sh" -- "$@"
FOOTER
