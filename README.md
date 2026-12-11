# Carolling Trackpad

**Knock, knock. It’s your laptop. It came carolling.**

Carolling Trackpad turns a Mac’s Force Touch trackpad into a tiny jukebox. It drives the haptic motor to play the melody through the glass, not through the speakers. *Silent Night* and *Jingle Bells* are included and work offline once installed.

## Install and play on a Mac

You’ll need a Force Touch MacBook or a compatible Magic Trackpad, macOS 12 or later (Intel Macs may need macOS 13 when building with just the Command Line Tools), and Swift 5.7 or later from Xcode or the Command Line Tools. If you don’t have the tools yet, run `xcode-select --install` and wait for it to finish.

Download `carols.sh` from the [latest GitHub release](https://github.com/daveohua/carolling-trackpad/releases/latest). Run it from the directory you saved it in:

```sh
sh ./carols.sh
```

The installer builds locally from the bundled source, installs `~/.local/bin/nospeaker` and the scores in `~/.local/share/nospeaker/carols/`, and opens **The Doorstep Caroler**. No Git checkout, VM access, or administrator privileges are needed. Reinstalling replaces `nospeaker` and the bundled scores. Use `sh ./carols.sh --install-only` to install without opening the menu.

Mute your Mac and put it on a table. In a terminal at least 80×24, press **1** for *Silent Night* or **2** for *Jingle Bells*, or use the **arrow keys** and **Enter**. **Space** stops playback and **Q** quits. Smaller terminals use a line menu: type a number or `q` and press **Enter**.

## Replay offline

```sh
~/.local/bin/nospeaker --jukebox
~/.local/bin/nospeaker --carol jingle-bells
~/.local/bin/nospeaker --list-carols
```

- Add `--external` to use a compatible Force Touch Magic Trackpad rather than the built-in one.
- Add `--plain` to `--jukebox` for the line menu, or `--dry-run` to preview timing and note counts without opening a trackpad.
- The third slot, *Have Yourself a Merry Little Christmas*, is optional. If you have a score you can use, save it as `have-yourself.notes` alongside the bundled scores or in a directory passed with `--library DIRECTORY`. See the [score format](#bring-your-own-melody-or-audio) and [score credits](carols/SCORES.md).

On Linux with Swift 5.7 or newer, the same installer builds a preview-only CLI. Use `--dry-run` with playback commands after installation. The trackpad playback path uses Apple’s private `MultitouchSupport` framework, so hardware and macOS compatibility can vary.

## Build from source

```sh
git clone https://github.com/daveohua/carolling-trackpad.git
cd carolling-trackpad
./setup.sh
~/.local/bin/nospeaker --carol silent-night --dry-run
```

To install somewhere else, set `PREFIX` for both installation and playback so the CLI finds the scores:

```sh
PREFIX="$HOME/caroler" ./setup.sh
PREFIX="$HOME/caroler" "$HOME/caroler/bin/nospeaker" --jukebox
```

To generate the same standalone source installer used by the release:

```sh
mkdir -p dist
./make-installer.sh --jukebox > dist/carols.sh
```

## Bring your own melody or audio

```sh
~/.local/bin/nospeaker --notes melody.notes --dry-run
~/.local/bin/nospeaker --waveform audio.wav --dry-run
~/.local/bin/nospeaker --waveform voice.wav --sweet-spot --dry-run
```

A `.notes` score contains one `start-ms duration-ms MIDI-note` row per note (for example, `0 300 81` plays A5 for 300 ms). Times are measured from the start of the score and notes must be ordered and nonoverlapping. See the [carol renderer](carols/README.md) for generating scores or sung WAVs from MIDI.

Waveform input accepts 16-bit PCM WAV (1–192 kHz) and approximates it using up to three tones at a time. `--formants` favors two vocal resonances; `--sweet-spot` folds those resonances into the motor’s singing register. On a Force Touch Mac, omit `--dry-run` to play through the glass. Running `nospeaker` with no arguments still opens the original show on macOS.

## Credits

The Doorstep Caroler and this fork are by David Ohuabunwa, built on Cody Collier’s [NO SPEAKER](https://github.com/os6/nospeaker). See the [MIT license](LICENSE) and [score credits](carols/SCORES.md).
