# MIDI to one singing voice

`render.py` selects a melody from an existing MIDI using a hand-aligned score. It removes the accompaniment,
then writes a one-channel MIDI with lyric events, a direct `.notes` score for `nospeaker --notes`, and a
**mono, 16-bit PCM WAV** for `nospeaker --waveform`.
Flite provides the sound of the English phonemes; WORLD re-pitches the voiced parts to the MIDI notes and
stretches the vowels to fit. This is synthetic singing, not speech overlaid on an instrumental track.

## Render from source

Install Flite (`sudo apt install flite` on Debian/Ubuntu) and Python 3.10 or newer. A C++ compiler may be
needed to build `pyworld`. To render *Silent Night* from the repository root:

```sh
mkdir -p build/carols
python3 -m venv build/carols/.venv
build/carols/.venv/bin/pip install -r carols/requirements.txt
curl -fsSL https://www.classicalmidi.co.uk/music2/2716silentnightholy.mid -o build/carols/silent-night-source.mid
build/carols/.venv/bin/python carols/render.py \
  build/carols/silent-night-source.mid carols/silent-night.json build/carols/silent-night
~/.local/bin/nospeaker --waveform build/carols/silent-night.wav --dry-run
```

On a Force Touch Mac, omit `--dry-run` to play the WAV through the trackpad. The WAVs are standalone; you
only need Flite and the Python packages on the machine doing the rendering.

The [Silent Night MIDI](https://www.classicalmidi.co.uk/music2/2716silentnightholy.mid) and
[Jingle Bells MIDI](https://www.classicalmidi.co.uk/music2/2775jinglebells.mid) are sequenced by B.S. Lengton.
The similarly named `3183xmas3.mid` is Katsuhiro Oguri's arrangement of *O Holy Night*, not *Silent Night*.
The [Have Yourself a Merry Little Christmas MIDI](https://www.classicalmidi.co.uk/music3/3182xmas1.mid) is
arranged and performed by Katsuhiro Oguri. The source MIDI files and generated WAVs are not checked in.

## Compare direct notes with “la”

Use the [Jingle Bells source MIDI](https://www.classicalmidi.co.uk/music2/2775jinglebells.mid) and render
with one `la` per note. `--transpose 9` puts this source melody in A5–B6 as a whole, preserving intervals:

```sh
build/carols/.venv/bin/python carols/render.py jingle-bells-source.mid carols/jingle-bells.json \
  build/carols/jingle-bells-trackpad --transpose 9 --la
~/.local/bin/nospeaker --notes build/carols/jingle-bells-trackpad.notes
~/.local/bin/nospeaker --waveform build/carols/jingle-bells-trackpad.wav --sweet-spot
```

The first playback bypasses synthesis and spectrum analysis; the second runs the sung vowel through
waveform analysis. To package both for a Mac, use `./make-installer.sh melody.notes --notes comparison.wav`.
The installer plays the score and keeps both assets under `~/.local/share/nospeaker/` for offline replay.

## Cue format

`track` selects a track by its MIDI name. `transpose` (optional) moves the whole vocal line by a number
of semitones, and `stretch` (optional) multiplies the original elapsed times. Each item in `phrases` is
a group of `[lyric label, note cues, Flite phones]` entries:

```json
["Si-", "0:69 .75:71", "s ay"]
```

Each `beat:pitch` cue selects a particular note onset in the input track. Put multiple cues under one
syllable to sing them on the same vowel. New phrases allow a rest where the source has space; within
phrases, each syllable runs up to the next one. A polyphonic input needs human cueing to distinguish
melody notes from accompaniment.
