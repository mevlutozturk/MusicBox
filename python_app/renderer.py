import math, tkinter as tk
from config import COLORS, DEFAULT_NOTE_MAX, DEFAULT_NOTE_MIN, DEFAULT_PIXELS_PER_SECOND, WHITE_NOTES, BLACK_NOTES
from midi_parser import MidiParser
from playback import PlaybackEngine
class PianoRollRenderer:
    def __init__(self,canvas:tk.Canvas,midi_parser:MidiParser,playback:PlaybackEngine): self.canvas=canvas; self.midi_parser=midi_parser; self.playback=playback; self.note_min=DEFAULT_NOTE_MIN; self.note_max=DEFAULT_NOTE_MAX; self.pixels_per_second=DEFAULT_PIXELS_PER_SECOND
    def note_x(self,note:int,w:int)->float:
        span=self.note_max-self.note_min+1; note=max(self.note_min,min(self.note_max,note)); return (note-self.note_min)*(w/span)
    def note_width(self,w:int)->float: return max(6.0, w/(self.note_max-self.note_min+1))
    def redraw(self):
        self.canvas.delete('all'); w=max(1,self.canvas.winfo_width()); h=max(1,self.canvas.winfo_height()); piano_h=max(110,int(h*0.18)); roll_bottom=h-piano_h; playline_y=max(8,roll_bottom-8)
        self.draw_grid(w,roll_bottom,playline_y); self.draw_notes(w,roll_bottom,playline_y); self.draw_playline(w,playline_y); self.draw_piano(w,h,piano_h); self.draw_info()
    def draw_grid(self,w,roll_bottom,playline_y):
        nw=self.note_width(w)
        for note in range(self.note_min,self.note_max+1):
            x=self.note_x(note,w); color='#1b2236' if (note%12) in WHITE_NOTES else '#121726'; self.canvas.create_rectangle(x,0,x+nw,roll_bottom,fill=color,outline=''); self.canvas.create_line(x,0,x,roll_bottom,fill=COLORS['grid'])
        sec=math.floor(max(0.0,self.playback.current_song_time-5))
        while sec <= self.playback.current_song_time+5:
            y=playline_y-(sec-self.playback.current_song_time)*self.pixels_per_second
            if 0 <= y <= roll_bottom: self.canvas.create_line(0,y,w,y,fill='#20263a')
            sec += 0.5
    def draw_notes(self,w,roll_bottom,playline_y):
        if not self.midi_parser.events:
            self.canvas.create_text(w//2,roll_bottom//2,text='MIDI dosyası yükleyin',fill='#6f7ea8',font=('Arial',24,'bold')); return
        nw=self.note_width(w); visible_start=self.playback.current_song_time-(roll_bottom-playline_y)/self.pixels_per_second-1.0; visible_end=self.playback.current_song_time+playline_y/self.pixels_per_second+1.0
        for e in self.midi_parser.events:
            if e.end < visible_start or e.start > visible_end: continue
            x1=self.note_x(e.note,w); x2=x1+nw; y1=playline_y-(e.end-self.playback.current_song_time)*self.pixels_per_second; y2=playline_y-(e.start-self.playback.current_song_time)*self.pixels_per_second
            color=COLORS['white_note'] if (e.note%12) in WHITE_NOTES else COLORS['black_note']
            if e.played and not e.off_sent: color=COLORS['active']
            self.canvas.create_rectangle(x1+1,y1,x2-1,y2,fill=color,outline=COLORS['note_border'],width=1)
            if y2-y1 > 18: self.canvas.create_text(x1+3,y1+2,anchor='nw',text=f'{e.note} M{e.motor}',fill='#081018',font=('Arial',8,'bold'))
    def draw_playline(self,w,y): self.canvas.create_line(0,y,w,y,fill=COLORS['playline'],width=3); self.canvas.create_text(w-10,y-6,anchor='se',text='PLAY',fill=COLORS['playline'],font=('Arial',11,'bold'))
    def draw_piano(self,w,h,piano_h):
        y0=h-piano_h; y1=h; nw=self.note_width(w); self.canvas.create_rectangle(0,y0,w,y1,fill='#101522',outline='')
        for note in range(self.note_min,self.note_max+1):
            if (note%12) not in WHITE_NOTES: continue
            x=self.note_x(note,w); fill='#f2f4f8'
            if note in self.playback.active_keys: fill=COLORS['active']
            self.canvas.create_rectangle(x,y0,x+nw,y1,fill=fill,outline='#1e2536')
            if note%12 == 0: self.canvas.create_text(x+4,y1-16,anchor='sw',text=f'C{note//12-1}',fill='#2a3142',font=('Arial',9,'bold'))
        black_h=int(piano_h*0.62); black_w=nw*0.62
        for note in range(self.note_min,self.note_max+1):
            if (note%12) not in BLACK_NOTES: continue
            xc=self.note_x(note,w)+nw*0.5; self.canvas.create_rectangle(xc-black_w/2,y0,xc+black_w/2,y0+black_h,fill='#11151f',outline='#000000')
    def draw_info(self): self.canvas.create_text(12,12,anchor='nw',text=f'Zaman: {self.playback.current_song_time:.2f}s / {self.midi_parser.length_seconds:.2f}s    Transpose: {self.playback.transpose:+d}',fill=COLORS['text'],font=('Arial',11,'bold'))
