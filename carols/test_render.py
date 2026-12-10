import shutil
import tempfile
import unittest
from pathlib import Path

import mido
import numpy as np
from scipy.io import wavfile

from render import arrangement, la_line, write_midi, write_notes, write_wave


class RenderTest(unittest.TestCase):
    def setUp(self):
        midi = mido.MidiFile(ticks_per_beat=480)
        tempo = midi.add_track()
        tempo.append(mido.MetaMessage('set_tempo', tempo=600000))
        melody = midi.add_track('Piano')
        melody.append(mido.Message('note_on', note=60, velocity=45))  # accompaniment
        melody.append(mido.Message('note_on', note=69, velocity=90))
        melody.append(mido.Message('note_off', note=69, time=240))
        melody.append(mido.Message('note_on', note=71, velocity=89))
        melody.append(mido.Message('note_off', note=71, time=240))
        melody.append(mido.Message('note_off', note=60))
        score = {'track': 'Piano', 'transpose': -12, 'phrases': [[['See', '0:69 .5:71', 's iy']]]}
        self.line = arrangement(midi, score)

    def test_solo_midi_preserves_melisma(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'melody.mid'
            write_midi(path, self.line)
            track = mido.MidiFile(path).tracks[0]
        self.assertEqual([e.text for e in track if e.type == 'lyrics'], ['See'])
        self.assertEqual([e.note for e in track if e.type == 'note_on'], [57, 59])
        self.assertEqual([e.time for e in track if e.type == 'note_off'], [300, 300])
        self.assertEqual([e.type for e in track if e.type.startswith('note_')], ['note_on', 'note_off'] * 2)

    def test_la_preserves_direct_note_score(self):
        la = la_line(self.line)
        self.assertEqual([s.phones for s in la], ['l aa', 'l aa'])
        with tempfile.TemporaryDirectory() as directory:
            original = Path(directory) / 'melisma.notes'
            comparison = Path(directory) / 'comparison.notes'
            write_notes(original, self.line)
            write_notes(comparison, la)
            self.assertEqual(comparison.read_text().splitlines()[1:], ['180 300 57', '480 300 59'])
            self.assertEqual(original.read_bytes(), comparison.read_bytes())

    @unittest.skipUnless(shutil.which('flite'), 'Flite not installed')
    def test_pcm_has_the_selected_pitches(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'voice.wav'
            write_wave(path, self.line, 'flite')
            rate, pcm = wavfile.read(path)
        self.assertEqual((rate, pcm.ndim, pcm.dtype, len(pcm)), (16000, 1, np.dtype('int16'), 16000))
        for start, end, target in [(0.29, 0.46, 220), (0.53, 0.74, 247)]:
            audio = pcm[round(start * rate):round(end * rate)]
            spectrum = np.abs(np.fft.rfft(audio * np.hanning(len(audio))))
            frequencies = np.fft.rfftfreq(len(audio), 1 / rate)
            mask = (frequencies >= 180) & (frequencies <= 280)
            self.assertAlmostEqual(frequencies[mask][spectrum[mask].argmax()], target, delta=9)


if __name__ == '__main__':
    unittest.main()
