```text
────────────────────────  a90.com presents  ─────────────────────────

    _   __ ____      _____  ____   ______ ___     __ __  ______ ____
   / | / // __ \    / ___/ / __ \ / ____//   |   / //_/ / ____// __ \
  /  |/ // / / /    \__ \ / /_/ // __/  / /| |  / ,<   / __/  / /_/ /
 / /|  // /_/ /    ___/ // ____// /___ / ___ | / /| | / /___ / _, _/
/_/ |_/ \____/    /____//_/    /_____//_/  |_|/_/ |_|/_____//_/ |_|

─  haptic voice synthesis  ─────────────────────────────  trackpad  ─
```

**Mute your Mac. Your trackpad will still talk.**

There's no speaker in a MacBook trackpad, just a small haptic motor that taps the glass so you feel a click.
NO SPEAKER drives that motor up to 4,000 times a second, fast enough to make sound you can hear, and turns it
into a voice. It talks, sings, raps, and becomes an instrument under your finger.

One command. About a minute and a half. No speakers used.

[Watch the demo on X](https://x.com/codycollier/status/2124505859883716918), with the sound on.

## The Doorstep Caroler

*Knock, knock. It’s your laptop. It came caroling.*

From a laptop with SSH access to the exe.dev VM hosting the jukebox, install and open it in one line:

```sh
ssh -T cycling-prep.exe.xyz 'cat ~/carols.sh' | sh
```

Mute your Mac and listen to the trackpad. Press **1–3** to play *Silent Night*, *Jingle Bells*, or
*Have Yourself a Merry Little Christmas*, or use **↑/↓** and **Enter** to choose. **Space** stops playback
and **Q** says goodnight. The jukebox uses the original show’s full-screen layout in an 80×24 or larger
terminal. On a smaller terminal or with `--plain`, it uses a line menu instead.

After installation, replay offline with `~/.local/bin/nospeaker --jukebox`, or **skip the menu**:

```sh
~/.local/bin/nospeaker --carol jingle-bells
~/.local/bin/nospeaker --list-carols
```

The CLI and jukebox play the same score, one tone per note. The CLI reports how many writes the motor
accepted. Use `--external` for a Magic Trackpad or `--dry-run` to verify the score without hardware.
The installer saves the scores under `~/.local/share/nospeaker/carols/` and removes its temporary build
files before opening the menu.

## 01 / before you start

```text
[ mute your mac ]        it still talks; that's the point
[ put it on a table ]    on your lap it's much quieter
[ hands off the glass ]  until it asks you to touch it
```

**Space** skips a part. **q** or **Ctrl-C** goes to the end.

## 02 / run it

`[ one line ]`

```sh
curl -fsSL a90.com/nospeaker | sh
```

Downloads the latest release to `~/.local/bin/nospeaker` and starts the show. `a90.com/nospeaker` points
to [play.sh](play.sh) in this repo, so you can read what it runs first.

`[ download ]`

Grab `nospeaker.zip` from the [latest release](https://github.com/os6/nospeaker/releases/latest),
unzip it and run `./nospeaker` in Terminal. Signed with a Developer ID and notarized by Apple.

`[ from source ]`

Needs Xcode or the Command Line Tools (`xcode-select --install`). Builds one program for Apple Silicon
and Intel Macs. Built with only the Command Line Tools, the Intel part needs macOS 13 or later.

```sh
git clone https://github.com/os6/nospeaker
cd nospeaker
./build.sh
./nospeaker
```

## 03 / play with it

```text
./nospeaker "hello there"            say anything
./nospeaker --voice Daniel "hello"   in another macOS voice
./nospeaker --sweep                  a rising tone, 100 Hz to 4 kHz
./nospeaker --waveform audio.wav     play audio as trackpad vibrations instead of using say
./nospeaker --notes melody.notes    play a melody directly, one tone at a time

--dark                               white on black
--plain                              no visuals, plain text
--external                           play through an external Magic Trackpad
```

### Waveform input

From this checkout, `./setup.sh` builds and installs `nospeaker` in `~/.local/bin` (or `$PREFIX/bin` if
`PREFIX` is set). It replaces any existing binary at that location. On macOS, setup uses `build.sh` and
requires the Xcode Command Line Tools. On Linux, put Swift 5.7 or later on `PATH`; the installed command
can analyze a waveform, but cannot drive a trackpad. Pass arguments after `--` to install and run in one step:

```sh
./setup.sh -- --waveform audio.wav --dry-run
```

You can also install it without a local checkout:

```sh
curl -fsSL https://raw.githubusercontent.com/daveohua/carolling-trackpad/main/setup.sh |
  sh -s -- --repo https://github.com/daveohua/carolling-trackpad.git --ref main
```

`--waveform` accepts standard 16-bit PCM WAV files at 1–192 kHz, including stereo (channels are averaged).
There is no call to `say`. By default the motor plays up to three dominant frequencies between 100 Hz and
4 kHz per 20 ms slice. For vocals, add `--formants` after the file name to use up to two resonances from the
same linear-prediction method as the speech path. The upper resonance can reach 4 kHz when present in the
signal. Unlike the original speech path, waveform formant mode does not retrigger the tones at the detected
voice pitch. These modes approximate audio rather than replay PCM: phase and out-of-band frequencies aren't
reproduced. If the upper tones are weak, try `--sweet-spot` instead of `--formants` to move both tones by
whole octaves into the original singing hook’s A5–C7 register (about 880–2,093 Hz). This keeps pitch
classes and the same motor strength, but can change the octave of individual tones. Nearly coincident
tones are combined into one. Use `--external` for a Magic Trackpad, or `--dry-run` to inspect the frames
without opening any trackpad. To convert another audio format, use `ffmpeg -i input.mp3 -c:a pcm_s16le audio.wav`.

Try this test waveform: 440 Hz and 1,200 Hz together for one second, followed by half a second of silence.

```sh
ffmpeg -f lavfi -i "aevalsrc='if(lt(t,1),0.50*sin(2*PI*440*t)+0.25*sin(2*PI*1200*t),0)':s=48000:d=1.5" \
  -c:a pcm_s16le demo.wav
~/.local/bin/nospeaker --waveform demo.wav --dry-run
# On a Force Touch Mac, remove --dry-run to play it through the motor.
```

To install and play the demo from an SSH host without publishing a GitHub fork, run
`./make-installer.sh demo.wav > build/install-demo.sh` on that host (create `build/` first), then run this
on the laptop:

```sh
ssh -T VM.exe.xyz 'cat ~/nospeaker/build/install-demo.sh' | sh
```

The laptop builds and plays the bundled demo on macOS, or analyzes it on Linux. To use your own local WAV,
pass arguments to the installer: `| sh -s -- --waveform "$PWD/audio.wav"`.

### Direct melodies

`--notes` bypasses speech and waveform analysis. Each score row is `start-ms duration-ms MIDI-note`.
For example, `0 300 81` starts A5 (880 Hz) at time zero for a nominal 300 ms. Rows must be ordered and
nonoverlapping. A short release separates repeated notes. Use `--dry-run` to inspect pitches or `--external`
to select a Magic Trackpad. See [the carol renderer](carols/README.md) to generate a score from MIDI or
compare it with a sung waveform.

## 04 / needs

A Force Touch trackpad (built into MacBooks from 2015 on, or a Magic Trackpad 2 or newer), and macOS 12 or
later. Without a Force Touch trackpad, it says so and exits.

```text
tested on

MacBook Pro (Mac17,10)         M5 Max   macOS 27.2.1   everything works
MacBook Pro (MacBookPro15,1)   Intel    macOS 15.7.4   works, built from source
```

Not tested yet: a Magic Trackpad, and versions of macOS older than 15. MultitouchSupport is private, so
older systems may lack the functions it uses, and loudness differs between trackpads. If you try it on another
Mac, open an issue with your model, your macOS version and how it sounded.

## 05 / how it works

```text
say ──▶ formants ──▶ two tones ──▶ motor ──▶ glass
        per 10 ms    F1 + F2       haptics   sound
```

**Why you can hear it.** The trackpad has no speaker, but the motor moves the glass. Driven back and forth
hundreds or thousands of times a second, the glass vibrates fast enough to make sound you can hear. It's quiet
because the motor is built for short taps, not for sound.

**The motor.** `MultitouchSupport` is the private framework macOS uses for the trackpad. Its function
`MTActuationCreateFromDictionary` takes a description of a vibration, a list of sine tones with a frequency,
a strength and a length each, and `MTActuationActuate` plays it on the motor. Apple's public haptics API only
offers three fixed taps.

**The range.** Measured with the MacBook's own microphone, every semitone from 98 Hz to 3,951 Hz: how loud it
is over a quiet room, and how much of the sound is the note itself.

```text
│                                      ###
│                          #+#     +++#####        #
│                         +#+#+   .+++#####       .#
│              .       ++++#+#+   .+++#####    # #.# #
│   ++        +. . #..+++++#+#++++.+++#####+ #####.###          .#
│   +++#.     +...+#..+++++#+#++++.+++#####+ #####.####+        .#
│  ++++#...   +...+#..+++++#+#++++.+++#####+.#####.####+        .#
│ .++++#...++++...+#..+++++#+#++++.+++#####+.#####.####+  +#    .#
│..++++#...++++...+#..+++++#+#++++.+++#####+.#####.####+#.+#  .#.#
│..++++#...++++...+#..+++++#+#++++.+++#####+.#####.####+#.+#+..#.#
└─────────────────────────────────────────────────────────────────
      131         262         523         1047        2093    3951
   public notes stop at 600 Hz ─┘

across: every semitone, in Hz · up: loudness, +16 to +34 dB
# clean note   + fair   . mostly buzz
```

It's loud from about 100 Hz to 4 kHz, with a few dead spots where the glass resonates. Its loudest, cleanest
notes are around 1 kHz, which covers the most important part of a voice.

**The voice.** macOS's own voice speaks the line into memory. Every 10 ms, linear prediction finds the voice's
two strongest resonances (formants), its loudness and its pitch. The motor plays those two resonances as tones,
restarted on every beat of the pitch, so they buzz like a voice instead of whistling. Hiss sounds (s, f, t)
become quick bursts of high tones. Two resonances beat three: in a blind test they were clearer, and louder,
because the motor's strength is split fewer ways.

It sounds robotic, and it's much easier to follow when you can read along, which is why the show types every
line as it speaks.

**The code.** One Swift file, [nospeaker.swift](nospeaker.swift), with no dependencies.

## 06 / caveats

- **Is it safe?** It never drives the motor past its normal maximum strength. Going past it is possible and
  louder, but the driver starts to stall, so nospeaker doesn't.
- MultitouchSupport is private and undocumented, so a macOS update could break this.

The MultitouchSupport function names were learned from the open-source Tactile project. Everything else was
measured on a MacBook.

```text
──────────────────────  thanks for listening  ───────────────────────
```

Made by [Cody Collier](https://x.com/codycollier) · [a90.com](https://a90.com) · [MIT license](LICENSE)
