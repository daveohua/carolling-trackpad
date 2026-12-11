"""Run with: python3 tests/test_waveform.py /path/to/nospeaker"""
import math
from pathlib import Path
import random
import re
import struct
import subprocess
import sys
import tempfile
import unittest
import wave


BINARY = Path(sys.argv.pop(1)).resolve()


class WaveformCommandTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.wav = Path(temp.name) / 'test waveform.wav'

    def write_wav(self, rate, count, sample):
        with wave.open(str(self.wav), 'wb') as wav:
            wav.setparams((2, 2, rate, 0, 'NONE', 'not compressed'))
            wav.writeframes(b''.join(struct.pack('<hh', *sample(i / rate)) for i in range(count)))

    def analyze(self, *options):
        return subprocess.run([BINARY, '--waveform', self.wav, '--dry-run', *options],
                              capture_output=True, text=True)

    def test_two_tones_then_silence(self):
        def sample(t):
            if t >= 1:
                return 0, 0
            # One tone per stereo channel; the mono mix should contain both.
            return (round(30000 * math.sin(math.tau * 440 * t)),
                    round(15000 * math.sin(math.tau * 1200 * t)))

        self.write_wav(48000, 72000, sample)
        result = self.analyze()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Duration: 1.500 s', result.stdout)
        self.assertIn('75 (50 active, 25 silent)', result.stdout)
        peaks = result.stdout.split('Strongest frame: ')[1].split(' (')[0]
        frequencies = [float(peak.removesuffix(' Hz')) for peak in peaks.split(', ')]
        self.assertEqual(len(frequencies), 2)
        self.assertAlmostEqual(frequencies[0], 440, delta=2)
        self.assertAlmostEqual(frequencies[1], 1200, delta=2)

    def test_formant_mode_keeps_two_resonances_including_upper_band(self):
        rate = 16000
        noise = random.Random(1776)
        resonators = [(2 * r * math.cos(math.tau * hz / rate), -r * r)
                      for hz, r in [(610, 0.96), (3700, 0.92)]]
        y1 = y2 = z1 = z2 = 0.0
        samples = []
        for _ in range(rate):
            excitation = noise.uniform(-1, 1)
            y = excitation + resonators[0][0] * y1 + resonators[0][1] * y2
            z = excitation + resonators[1][0] * z1 + resonators[1][1] * z2
            y2, y1, z2, z1 = y1, y, z1, z
            samples.append(y / 3 + z)
        scale = 20000 / max(map(abs, samples))
        self.write_wav(rate, rate, lambda t: (int(samples[round(rate * t)] * scale),) * 2)
        result = self.analyze('--formants')
        self.assertEqual(result.returncode, 0, result.stderr)
        pairs, singles = map(int, re.search(r'(\d+) two-tone frames, (\d+) one-tone frames', result.stdout).groups())
        self.assertGreater(pairs, 40)
        self.assertEqual(pairs + singles, 50)
        low, high = map(float, re.search(r'Strongest frame: ([\d.]+) Hz, ([\d.]+) Hz', result.stdout).groups())
        self.assertAlmostEqual(low, 610, delta=150)
        self.assertAlmostEqual(high, 3700, delta=250)

        folded = self.analyze('--sweet-spot')
        self.assertEqual(folded.returncode, 0, folded.stderr)
        self.assertIn('Sweet-spot mode:', folded.stdout)
        band = re.search(r'Modeled tone range: ([\d.]+)–([\d.]+) Hz', folded.stdout)
        self.assertGreaterEqual(float(band[1]), 880)
        self.assertLessEqual(float(band[2]), 2093.1)
        folded_pair = re.search(r'Strongest frame: ([\d.]+) Hz, ([\d.]+) Hz', folded.stdout)
        self.assertAlmostEqual(float(folded_pair[1]), 2 * low, delta=0.2)
        self.assertAlmostEqual(float(folded_pair[2]), high / 2, delta=0.2)

    def test_out_of_band_and_partial_frame(self):
        def sample(t):
            value = round(20000 * math.sin(math.tau * 6000 * t))
            return value, value

        self.write_wav(24000, 2520, sample)
        result = self.analyze()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Duration: 0.105 s', result.stdout)
        self.assertIn('6 (0 active, 6 silent)', result.stdout)

    def test_truncated_file(self):
        self.write_wav(16000, 100, lambda _: (0, 0))
        self.wav.write_bytes(self.wav.read_bytes()[:-1])
        result = self.analyze()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Invalid or truncated', result.stderr)

    def test_direct_note_pitches_and_timing(self):
        notes = self.wav.with_suffix('.notes')
        notes.write_text('# start-ms duration-ms MIDI-note\n50 150 81\n200 150 95\n')
        result = subprocess.run([BINARY, '--notes', notes, '--dry-run'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Duration: 0.350 s', result.stdout)
        self.assertIn('Notes: 2, one tone per note', result.stdout)
        self.assertIn('880.0–1975.5 Hz', result.stdout)

    def test_direct_notes_reject_overlapping_rows(self):
        notes = self.wav.with_suffix('.notes')
        notes.write_text('0 150 81\n100 150 95\n')
        result = subprocess.run([BINARY, '--notes', notes, '--dry-run'], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Line 2: expected nonoverlapping', result.stderr)

    def test_jukebox_selects_and_replays_direct_scores(self):
        for name, pitch in [('silent-night', 81), ('jingle-bells', 86), ('have-yourself', 88)]:
            (self.wav.parent / f'{name}.notes').write_text(f'0 250 {pitch}\n')
        result = subprocess.run([BINARY, '--jukebox', '--dry-run', '--library', self.wav.parent],
                                input='1\n2\n3\n\nq\n', capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('THE DOORSTEP CAROLER', result.stdout)
        self.assertIn('Preview: Silent Night · ', result.stdout)
        self.assertIn('Preview: Jingle Bells · ', result.stdout)
        self.assertEqual(result.stdout.count('Preview: Have Yourself a Merry Little Christmas · '), 2)
        self.assertIn('Goodnight from your trackpad', result.stdout)

    def test_named_carol_bypasses_jukebox(self):
        library = self.wav.parent
        (library / 'jingle-bells.notes').write_text('0 300 81\n300 250 88\n')
        result = subprocess.run([BINARY, '--carol', 'jingle-bells', '--library', library, '--dry-run'],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Preview: Jingle Bells', result.stdout)
        self.assertIn('2 notes', result.stdout)
        self.assertNotIn('DOORSTEP CAROLER', result.stdout)
        missing = subprocess.run([BINARY, '--carol', 'silent-night', '--library', library, '--dry-run'],
                                 capture_output=True, text=True)
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn('Score not installed', missing.stderr)
        listing = subprocess.run([BINARY, '--list-carols'], capture_output=True, text=True, check=True)
        self.assertIn('jingle-bells\tJingle Bells', listing.stdout)

    def test_bundled_carols_play_without_the_optional_score(self):
        library = Path(__file__).resolve().parents[1] / 'carols'
        result = subprocess.run([BINARY, '--jukebox', '--library', library, '--dry-run'],
                                input='1\n2\n3\nq\n', capture_output=True, text=True, check=True)
        self.assertIn('Preview: Silent Night', result.stdout)
        self.assertIn('Preview: Jingle Bells', result.stdout)
        self.assertIn('Have Yourself a Merry Little Christmas (score not installed)', result.stdout)
        self.assertIn('supply your own have-yourself.notes', result.stderr)

    def test_missing_file_argument(self):
        result = subprocess.run([BINARY, '--waveform'], capture_output=True, text=True)
        self.assertEqual(result.returncode, 64)
        self.assertIn('usage:', result.stderr)


if __name__ == '__main__':
    unittest.main()
