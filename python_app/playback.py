import time
from typing import Dict
from config import DEFAULT_MOTOR_NOTE_MAX, DEFAULT_MOTOR_NOTE_MIN, MOTORS
from midi_parser import MidiParser
from models import NoteEvent
from serial_comm import ArduinoSerial
from soundfont_player import SoundFontPlayer
class PlaybackEngine:
    def __init__(self,midi_parser:MidiParser,arduino:ArduinoSerial,soundfont:SoundFontPlayer):
        self.midi_parser=midi_parser; self.arduino=arduino; self.soundfont=soundfont; self.playing=False; self.paused=False; self.play_start_wall=0.0; self.pause_started_wall=0.0; self.pause_accum=0.0; self.current_song_time=0.0; self.active_keys:Dict[int,float]={}; self.live_active_notes:Dict[int,int]={}; self.transpose=0; self.motor_note_min=DEFAULT_MOTOR_NOTE_MIN; self.motor_note_max=DEFAULT_MOTOR_NOTE_MAX
    def reset(self):
        for e in self.midi_parser.events: e.played=False; e.off_sent=False
        self.current_song_time=0.0; self.pause_accum=0.0; self.play_start_wall=0.0; self.pause_started_wall=0.0; self.playing=False; self.paused=False; self.active_keys.clear()
    def play(self):
        if not self.midi_parser.events: return
        now=time.perf_counter()
        if not self.playing:
            self.playing=True; self.paused=False; self.play_start_wall=now; self.pause_accum=0.0; self.current_song_time=0.0
            for e in self.midi_parser.events: e.played=False; e.off_sent=False
            return
        if self.paused: self.paused=False; self.pause_accum += now-self.pause_started_wall
    def pause(self):
        if self.playing and not self.paused: self.paused=True; self.pause_started_wall=time.perf_counter()
    def stop(self): self.reset(); self.arduino.panic(MOTORS); self.soundfont.stop_all(); self.live_active_notes.clear()
    def map_note_for_motor(self,note:int)->int:
        mapped=note+self.transpose
        while mapped < self.motor_note_min: mapped += 12
        while mapped > self.motor_note_max: mapped -= 12
        return max(0,min(127,mapped))
    def update(self):
        if not self.playing or self.paused: return
        now=time.perf_counter(); self.current_song_time=max(0.0, now-self.play_start_wall-self.pause_accum)
        for e in self.midi_parser.events:
            if not e.played and self.current_song_time >= e.start: self.note_on(e)
            if e.played and not e.off_sent and self.current_song_time >= e.end: self.note_off(e)
        for n in [n for n,t in self.active_keys.items() if t <= self.current_song_time and n not in self.live_active_notes]: self.active_keys.pop(n,None)
        if self.current_song_time > self.midi_parser.length_seconds + 0.5: self.stop()
    def note_on(self,e:NoteEvent):
        if e.motor is None: return
        self.soundfont.note_on(e.note,e.velocity); self.arduino.send_note_on(e.motor,self.map_note_for_motor(e.note),max(30,int(e.duration*1000))); e.played=True; self.active_keys[e.note]=e.end
    def note_off(self,e:NoteEvent):
        if e.motor is None: return
        self.soundfont.note_off(e.note); self.arduino.send_note_off(e.motor); e.off_sent=True
    def trigger_live_note_on(self,note:int,velocity:int=100):
        if note in self.live_active_notes: return
        used=set(self.live_active_notes.values()); motor=next((m for m in range(MOTORS) if m not in used),0)
        self.live_active_notes[note]=motor; self.soundfont.note_on(note,velocity); self.arduino.send_note_on(motor,self.map_note_for_motor(note),60000); self.active_keys[note]=self.current_song_time+3600
    def trigger_live_note_off(self,note:int):
        motor=self.live_active_notes.pop(note,None); self.soundfont.note_off(note)
        if motor is not None: self.arduino.send_note_off(motor)
        self.active_keys.pop(note,None)
