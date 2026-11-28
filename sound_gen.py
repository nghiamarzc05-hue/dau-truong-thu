import math
import struct
import wave
import os
import pygame

AUDIO_DIR = os.path.join(os.path.dirname(__file__), "assets", "sounds")

def generate_wave(filename, duration, freq_func, volume=0.3, sample_rate=44100):
    os.makedirs(AUDIO_DIR, exist_ok=True)
    filepath = os.path.join(AUDIO_DIR, filename)
    if os.path.exists(filepath):
        return filepath

    n_samples = int(duration * sample_rate)
    data = bytearray()
    
    for i in range(n_samples):
        t = i / sample_rate
        freq = freq_func(t, duration)
        envelope = 1.0
        if t < 0.05 * duration:
            envelope = t / (0.05 * duration)
        elif t > 0.7 * duration:
            envelope = max(0.0, 1.0 - (t - 0.7 * duration) / (0.3 * duration))
            
        sample = volume * envelope * math.sin(2 * math.pi * freq * t)
        sample += 0.2 * volume * envelope * math.sin(4 * math.pi * freq * t)
        sample = max(-1.0, min(1.0, sample))
        int_sample = int(sample * 32767)
        data.extend(struct.pack("<h", int_sample))
        
    with wave.open(filepath, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(data)
        
    return filepath

def generate_polyphonic_music(filename, duration, note_events, volume=0.22, sample_rate=44100):
    """
    Sinh bản nhạc hoàn chỉnh nhiều bè (Melody + Chords + Bass)
    note_events: list of (start_time, dur, freq, vol_factor, wave_type)
    """
    os.makedirs(AUDIO_DIR, exist_ok=True)
    filepath = os.path.join(AUDIO_DIR, filename)
    if os.path.exists(filepath):
        return filepath

    n_samples = int(duration * sample_rate)
    # Use float buffer for mixing
    buffer = [0.0] * n_samples

    for (start, dur, freq, vol, wtype) in note_events:
        start_idx = int(start * sample_rate)
        note_samples = int(dur * sample_rate)
        end_idx = min(n_samples, start_idx + note_samples)

        for i in range(start_idx, end_idx):
            t_note = (i - start_idx) / sample_rate
            # ADSR Envelope
            env = 1.0
            if t_note < 0.04:
                env = t_note / 0.04
            elif t_note > dur - 0.08:
                env = max(0.0, (dur - t_note) / 0.08)
            else:
                env = 1.0 - 0.2 * (t_note / dur)

            # Harmonic synthesis based on instrument type
            if wtype == "melody":
                # Warm bell / synth lead
                s = math.sin(2 * math.pi * freq * t_note)
                s += 0.3 * math.sin(4 * math.pi * freq * t_note)
                s += 0.1 * math.sin(6 * math.pi * freq * t_note)
            elif wtype == "bass":
                # Deep bass triangle/sine
                s = math.sin(2 * math.pi * freq * t_note)
                s += 0.4 * math.sin(4 * math.pi * freq * t_note)
            elif wtype == "pad":
                # Soft chord pad
                s = math.sin(2 * math.pi * freq * t_note)
                s += 0.25 * math.sin(3 * math.pi * freq * t_note)
            elif wtype == "beat":
                # Low percussive thud
                pitch = max(30, freq * math.exp(-30 * t_note))
                s = math.sin(2 * math.pi * pitch * t_note)
            else:
                s = math.sin(2 * math.pi * freq * t_note)

            buffer[i] += s * env * vol * volume

    # Convert to 16-bit PCM with clipping prevention
    data = bytearray()
    max_val = max(1.0, max(abs(x) for x in buffer))
    norm_factor = 0.95 / max_val

    for val in buffer:
        sample = max(-1.0, min(1.0, val * norm_factor))
        int_sample = int(sample * 32767)
        data.extend(struct.pack("<h", int_sample))

    with wave.open(filepath, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(data)

    return filepath

# Frequency helper
NOTE_FREQS = {
    "C3": 130.81, "D3": 146.83, "E3": 164.81, "F3": 174.61, "G3": 196.00, "A3": 220.00, "B3": 246.94,
    "C4": 261.63, "D4": 293.66, "E4": 329.63, "F4": 349.23, "G4": 392.00, "A4": 440.00, "B4": 493.88,
    "C5": 523.25, "D5": 587.33, "E5": 659.25, "F5": 698.46, "G5": 783.99, "A5": 880.00, "B5": 987.77,
    "C6": 1046.50
}

def build_farm_bgm():
    """Nhạc nông trại du dương, mộc mạc, yên bình (C major - G - Am - F)"""
    duration = 16.0 # 16 seconds loopable track
    events = []
    
    # Chord progression: C - G - Am - F (4 bars, 4 beats each, 1s per beat = 16s)
    chords = [
        # Bar 1: C major
        (0.0, 4.0, [("C3", "bass"), ("C4", "pad"), ("E4", "pad"), ("G4", "pad")]),
        # Bar 2: G major
        (4.0, 4.0, [("G3", "bass"), ("B3", "pad"), ("D4", "pad"), ("G4", "pad")]),
        # Bar 3: A minor
        (8.0, 4.0, [("A3", "bass"), ("C4", "pad"), ("E4", "pad"), ("A4", "pad")]),
        # Bar 4: F major
        (12.0, 4.0, [("F3", "bass"), ("A3", "pad"), ("C4", "pad"), ("F4", "pad")])
    ]

    for bar_start, bar_dur, chord_notes in chords:
        for note_name, ntype in chord_notes:
            freq = NOTE_FREQS.get(note_name, 261.63)
            vol = 0.35 if ntype == "bass" else 0.22
            events.append((bar_start, bar_dur, freq, vol, ntype))

    # Cheerful rustic melody (Harp / Acoustic chime)
    melody = [
        # Bar 1 (C)
        (0.0, 0.7, "E5"), (0.8, 0.7, "G5"), (1.6, 0.7, "C6"), (2.4, 0.6, "G5"), (3.0, 0.8, "E5"),
        # Bar 2 (G)
        (4.0, 0.7, "D5"), (4.8, 0.7, "G5"), (5.6, 0.7, "B5"), (6.4, 0.6, "G5"), (7.0, 0.8, "D5"),
        # Bar 3 (Am)
        (8.0, 0.7, "C5"), (8.8, 0.7, "E5"), (9.6, 0.7, "A5"), (10.4, 0.6, "G5"), (11.0, 0.8, "E5"),
        # Bar 4 (F)
        (12.0, 0.7, "F5"), (12.8, 0.7, "A5"), (13.6, 0.7, "C6"), (14.4, 0.6, "B5"), (15.0, 0.9, "G5")
    ]

    for start, dur, note_name in melody:
        freq = NOTE_FREQS.get(note_name, 440.0)
        events.append((start, dur, freq, 0.45, "melody"))

    return generate_polyphonic_music("bgm_farm.wav", duration, events, volume=0.28)

def build_battle_bgm():
    """Nhạc đấu trường kịch tính, nhịp nhanh, dồn dập (D minor - Bb - C - A)"""
    duration = 12.0 # 12 seconds loopable track
    events = []

    # Battle Chords (D minor, Bb, C, A)
    chords = [
        (0.0, 3.0, [("D3", "bass"), ("F4", "pad"), ("A4", "pad")]),
        (3.0, 3.0, [("B3", "bass"), ("D4", "pad"), ("F4", "pad")]),
        (6.0, 3.0, [("C3", "bass"), ("E4", "pad"), ("G4", "pad")]),
        (9.0, 3.0, [("A3", "bass"), ("C4", "pad"), ("E4", "pad")])
    ]

    for bar_start, bar_dur, chord_notes in chords:
        for note_name, ntype in chord_notes:
            freq = NOTE_FREQS.get(note_name, 220.0)
            events.append((bar_start, bar_dur, freq, 0.32, ntype))

    # Fast bass pulse & drums
    for t in [i * 0.375 for i in range(int(duration / 0.375))]:
        events.append((t, 0.25, 110.0, 0.4, "beat"))

    # Heroic tense melody
    battle_melody = [
        (0.0, 0.35, "D5"), (0.375, 0.35, "F5"), (0.75, 0.35, "A5"), (1.125, 0.6, "D6"), (1.875, 0.7, "A5"),
        (3.0, 0.35, "F5"), (3.375, 0.35, "D5"), (3.75, 0.35, "F5"), (4.125, 0.6, "B5"), (4.875, 0.7, "G5"),
        (6.0, 0.35, "E5"), (6.375, 0.35, "G5"), (6.75, 0.35, "C6"), (7.125, 0.6, "E6"), (7.875, 0.7, "C6"),
        (9.0, 0.35, "A5"), (9.375, 0.35, "C6"), (9.75, 0.35, "E6"), (10.125, 0.7, "D6"), (11.0, 0.8, "A5")
    ]

    for start, dur, note_name in battle_melody:
        freq = NOTE_FREQS.get(note_name, 440.0)
        events.append((start, dur, freq, 0.48, "melody"))

    return generate_polyphonic_music("bgm_battle.wav", duration, events, volume=0.32)

class SoundManager:
    def __init__(self):
        self.sounds = {}
        self.enabled = True
        self.sfx_enabled = True
        self.music_enabled = True
        self.current_bgm = None
        self.farm_bgm_path = None
        self.battle_bgm_path = None

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            self._generate_all_sounds()
            self._generate_bgm()
        except Exception as e:
            print(f"Sound init warning: {e}")
            self.enabled = False

    def _generate_all_sounds(self):
        try:
            f_click = generate_wave("click.wav", 0.08, lambda t, d: 800 - 400 * (t/d), 0.2)
            f_plant = generate_wave("plant.wav", 0.15, lambda t, d: 300 + 400 * (t/d), 0.3)
            f_water = generate_wave("water.wav", 0.25, lambda t, d: 500 + 100 * math.sin(30 * t), 0.25)
            f_harvest = generate_wave("harvest.wav", 0.3, lambda t, d: 523 if t < 0.1 else (659 if t < 0.2 else 784), 0.35)
            f_hit = generate_wave("hit.wav", 0.15, lambda t, d: 250 - 180 * (t/d), 0.4)
            f_magic = generate_wave("magic.wav", 0.35, lambda t, d: 400 + 600 * math.sin(15 * t), 0.3)
            f_win = generate_wave("win.wav", 0.5, lambda t, d: 440 + 400 * (t/d) + 100 * math.sin(40*t), 0.35)
            f_defeat = generate_wave("defeat.wav", 0.4, lambda t, d: 350 - 250 * (t/d), 0.35)
            f_eat = generate_wave("eat.wav", 0.2, lambda t, d: 450 + 150 * math.cos(25 * t), 0.3)
            f_equip = generate_wave("equip.wav", 0.18, lambda t, d: 600 + 300 * (t/d), 0.3)

            for name, path in [
                ("click", f_click), ("plant", f_plant), ("water", f_water),
                ("harvest", f_harvest), ("hit", f_hit), ("magic", f_magic),
                ("win", f_win), ("defeat", f_defeat), ("eat", f_eat),
                ("equip", f_equip)
            ]:
                self.sounds[name] = pygame.mixer.Sound(path)
        except Exception as e:
            print(f"Error loading SFX: {e}")

    def _generate_bgm(self):
        try:
            self.farm_bgm_path = build_farm_bgm()
            self.battle_bgm_path = build_battle_bgm()
        except Exception as e:
            print(f"Error building BGM: {e}")

    def play(self, sound_name):
        if not self.enabled or not self.sfx_enabled:
            return
        snd = self.sounds.get(sound_name)
        if snd:
            try:
                snd.play()
            except Exception:
                pass

    def play_bgm(self, bgm_type):
        """bgm_type: 'farm' hoặc 'battle'"""
        if not self.enabled or not self.music_enabled:
            return
        if self.current_bgm == bgm_type and pygame.mixer.music.get_busy():
            return

        target_path = self.farm_bgm_path if bgm_type == "farm" else self.battle_bgm_path
        if target_path and os.path.exists(target_path):
            try:
                pygame.mixer.music.load(target_path)
                pygame.mixer.music.set_volume(0.35)
                pygame.mixer.music.play(-1) # Loop indefinitely
                self.current_bgm = bgm_type
            except Exception as e:
                print(f"Error playing BGM: {e}")

    def toggle_sfx(self):
        self.sfx_enabled = not self.sfx_enabled
        return self.sfx_enabled

    def toggle_music(self):
        self.music_enabled = not self.music_enabled
        if not self.music_enabled:
            pygame.mixer.music.stop()
            self.current_bgm = None
        return self.music_enabled
