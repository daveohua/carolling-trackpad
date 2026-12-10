#!/usr/bin/env python3
"""Extract a marked vocal line from MIDI and sing it using Flite and WORLD."""
import argparse
from collections import defaultdict, deque
from dataclasses import dataclass
from functools import cache
import json
import math
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

import mido
import numpy as np
import pyworld
from scipy.io import wavfile

RATE = 16000  # Flite's slt voice; well above the trackpad's 4 kHz range
FRAME = 0.005
VOWELS = set('aa ae ah ao aw ax ay eh er ey ih iy ow oy uh uw'.split())


@dataclass
class Note:
    tick: int
    end: int
    pitch: int
    velocity: int


@dataclass
class Syllable:
    label: str
    phones: str
    notes: list[tuple[float, int, int]]  # (start seconds, pitch, velocity)
    end: float


def extract(midi, track_name):
    track, = (t for t in midi.tracks if t.name == track_name)
    opened, notes, tick = defaultdict(deque), [], 0
    for event in track:
        tick += event.time
        if event.type not in ('note_on', 'note_off') or event.channel == 9:
            continue
        key = event.channel, event.note
        if event.type == 'note_on' and event.velocity:
            opened[key].append((tick, event.velocity))
        elif opened[key]:
            start, velocity = opened[key].popleft()
            if tick > start:
                notes.append(Note(start, tick, event.note, velocity))
    return notes


def tempo_map(midi):
    points = [(0, 0.0, 500000)]
    tick = 0
    for event in mido.merge_tracks(midi.tracks):
        tick += event.time
        if event.type == 'set_tempo':
            old_tick, old_sec, old_tempo = points[-1]
            points.append((tick, old_sec + mido.tick2second(tick - old_tick, midi.ticks_per_beat, old_tempo), event.tempo))

    def at(tick):
        start, seconds, tempo = next(p for p in reversed(points) if p[0] <= tick)
        return seconds + mido.tick2second(tick - start, midi.ticks_per_beat, tempo)

    return at


def arrangement(midi, score):
    points = extract(midi, score['track'])
    time_at = tempo_map(midi)
    offset = None
    result = []
    for phrase in score['phrases']:
        selected = []
        for label, cues, phones in phrase:
            notes = []
            for cue in cues.split():
                beat, pitch = cue.split(':')
                tick = round(float(beat) * midi.ticks_per_beat)
                matches = [n for n in points if n.pitch == int(pitch) and abs(n.tick - tick) <= 0.015 * midi.ticks_per_beat]
                if not matches:
                    raise ValueError(f'{label}: no {score["track"]} note for {cue}')
                notes.append(min(matches, key=lambda n: abs(n.tick - tick)))
            selected.append((label, phones, notes))
        for i, (label, phones, notes) in enumerate(selected):
            if offset is None:
                offset = time_at(notes[0].tick)
            def time(tick):
                return 0.18 + (time_at(tick) - offset) * score.get('stretch', 1)

            starts = [(time(n.tick), n.pitch + score.get('transpose', 0), n.velocity) for n in notes]
            if i + 1 < len(selected):
                end = time(selected[i + 1][2][0].tick)
            else:
                end = time(notes[-1].end)
                # Very staccato piano notes still need room for the final consonant.
                end = max(end, starts[-1][0] + 0.125)
            if result and result[-1].end > starts[0][0]:
                result[-1].end = starts[0][0]
            result.append(Syllable(label, phones, starts, end))
    times = [t for s in result for t, _, _ in s.notes]
    if not result or any(b <= a for a, b in zip(times, times[1:])) or any(s.end <= s.notes[-1][0] for s in result):
        raise ValueError('Annotations must select a strictly ordered, nonempty melody.')
    return result


def note_events(line):
    for syllable in line:
        for i, (start, pitch, velocity) in enumerate(syllable.notes):
            end = syllable.notes[i + 1][0] if i + 1 < len(syllable.notes) else syllable.end
            yield round(1000 * start), round(1000 * end), pitch, velocity, syllable.label if i == 0 else None


def write_notes(path, line):
    rows = ['# start-ms duration-ms MIDI-note']
    rows.extend(f'{start} {end - start} {pitch}' for start, end, pitch, _, _ in note_events(line))
    path.write_text('\n'.join(rows) + '\n', encoding='ascii')


def write_midi(path, line):
    midi = mido.MidiFile(type=0, ticks_per_beat=1000)
    track = midi.add_track('Solo voice')
    track.append(mido.MetaMessage('set_tempo', tempo=1_000_000))  # one tick per millisecond
    track.append(mido.Message('program_change', program=53))  # GM Voice Oohs
    cursor = 0
    for start, end, pitch, velocity, lyric in note_events(line):
        if lyric is not None:
            track.append(mido.MetaMessage('lyrics', text=lyric, time=start - cursor))
            cursor = start
        track.append(mido.Message('note_on', note=pitch, velocity=velocity, time=start - cursor))
        track.append(mido.Message('note_off', note=pitch, time=end - start))
        cursor = end
    midi.save(path)


def la_line(line):
    return [Syllable('la', 'l aa', [note], syllable.notes[i + 1][0] if i + 1 < len(syllable.notes) else syllable.end)
            for syllable in line for i, note in enumerate(syllable.notes)]


@cache
def analyze_phone_audio(phones, flite):
    # Capture Flite's segment boundaries separately from the synthesized audio.
    with TemporaryDirectory() as directory:
        path = Path(directory) / 'phones.wav'
        process = subprocess.run([flite, '-voice', 'slt', '-psdur', '-p', phones, '-o', str(path)],
                                 check=True, capture_output=True)
        rate, pcm = wavfile.read(path)
    if rate != RATE or pcm.ndim != 1:
        raise ValueError(f'Expected mono {RATE} Hz from Flite, got {pcm.shape} at {rate} Hz.')
    segments = re.findall(r'([a-z]+):([0-9.]+)', process.stdout.decode())
    if not segments or not any(p in VOWELS for p, _ in segments):
        raise ValueError(f'Flite did not return a vowel and timings for {phones!r}.')
    # Padding lets WORLD measure voiced frames close to the boundaries of short syllables.
    pad = 0.04
    audio = np.pad(pcm.astype(np.float64) / 32768, round(pad * rate))
    rough, time = pyworld.dio(audio, rate, f0_floor=90, f0_ceil=600)
    f0 = pyworld.stonemask(audio, rough, time, rate)
    spectrum = pyworld.cheaptrick(audio, f0, time, rate)
    noise = pyworld.d4c(audio, f0, time, rate)
    return segments, pad, time, f0, spectrum, noise


def synthesize(syllable, flite):
    segments, pad, time, f0, spectrum, noise = analyze_phone_audio(syllable.phones, flite)
    start = syllable.notes[0][0]
    duration = syllable.end - start
    sample_count = round(syllable.end * RATE) - round(start * RATE)
    phones, ends = zip(*segments)
    source_bounds = np.array((0.0, *map(float, ends)))
    source_lengths = np.diff(source_bounds)
    vowels = np.array([p in VOWELS for p in phones])
    # Keep consonants short and stretch the vowel across one note or a melisma.
    target_lengths = source_lengths.copy()
    if np.any(~vowels):
        consonants = source_lengths[~vowels]
        target_lengths[~vowels] = consonants * min(0.72, duration * 0.46 / consonants.sum())
    target_lengths[vowels] *= (duration - target_lengths[~vowels].sum()) / target_lengths[vowels].sum()
    dest_bounds = np.r_[0, np.cumsum(target_lengths)]
    dest_time = np.arange(math.ceil(sample_count / (RATE * FRAME)) + 1) * FRAME
    source_time = np.interp(dest_time, dest_bounds, source_bounds) + pad
    pos = (source_time / FRAME).clip(0, len(time) - 1)
    j = pos.astype(int)
    k = (j + 1).clip(max=len(time) - 1)
    ratio = (pos - j)[:, None]
    sp = spectrum[j] * (1 - ratio) + spectrum[k] * ratio
    ap = noise[j] * (1 - ratio) + noise[k] * ratio
    pitches = [p for _, p, _ in syllable.notes]
    note_times = [t - start for t, _, _ in syllable.notes]
    idx = (np.searchsorted(note_times, dest_time, side='right') - 1).clip(min=0)
    pitch = np.array(pitches, dtype=float)[idx]
    pitch += 0.13 * np.sin(2 * np.pi * 5.1 * dest_time) * np.clip((dest_time - 0.16) / 0.27, 0, 1)
    target_f0 = 440 * np.exp2((pitch - 69) / 12)
    target_f0[f0[np.rint(pos).astype(int)] <= 0] = 0
    sound = pyworld.synthesize(target_f0, sp, ap, RATE)[:sample_count]
    # Bring the fundamental forward gently so it survives the trackpad's sparse tone selection.
    voiced = (target_f0 > 0).astype(float)
    gate = np.interp(np.arange(sample_count) / RATE, dest_time, voiced)
    hz = np.interp(np.arange(sample_count) / RATE, dest_time, target_f0)
    sound += np.sin(2 * np.pi * np.cumsum(hz) / RATE) * gate * min(0.065, 0.60 * np.std(sound))
    fade = min(sample_count // 2, round(0.008 * RATE))
    if fade:
        gain = np.sin(np.linspace(0, np.pi / 2, fade)) ** 2
        sound[:fade] *= gain
        sound[-fade:] *= gain[::-1]
    return sound


def write_wave(path, line, flite):
    audio = np.zeros(round((line[-1].end + 0.22) * RATE))
    for syllable in line:
        start = round(syllable.notes[0][0] * RATE)
        sound = synthesize(syllable, flite)
        audio[start:start + len(sound)] += sound
    peak = np.max(np.abs(audio))
    if not np.isfinite(peak) or peak <= 0:
        raise ValueError('Voice synthesis returned no usable signal.')
    wavfile.write(path, RATE, np.rint(audio / peak * 0.88 * 32767).astype(np.int16))
    return len(audio) / RATE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('midi', type=Path)
    parser.add_argument('score', type=Path, help='JSON lyric and melody cues; see carols/README.md')
    parser.add_argument('output', type=Path, help='output stem, without an extension')
    parser.add_argument('--flite', default='flite', help='path to Flite executable')
    parser.add_argument('--transpose', type=int, help='override the score transposition in semitones')
    style = parser.add_mutually_exclusive_group()
    style.add_argument('--la', action='store_true', help='sing one la per MIDI note instead of the lyrics')
    style.add_argument('--notes-only', action='store_true', help='write the note score and MIDI without synthesizing audio')
    args = parser.parse_args()
    score = json.loads(args.score.read_text())
    if args.transpose is not None:
        score['transpose'] = args.transpose
    line = arrangement(mido.MidiFile(args.midi), score)
    if args.la:
        line = la_line(line)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    duration = line[-1].end if args.notes_only else write_wave(args.output.with_suffix('.wav'), line, args.flite)
    write_midi(args.output.with_suffix('.mid'), line)
    write_notes(args.output.with_suffix('.notes'), line)
    print(f'{args.output}: {sum(len(s.notes) for s in line)} notes, {duration:.2f} s')


if __name__ == '__main__':
    main()
