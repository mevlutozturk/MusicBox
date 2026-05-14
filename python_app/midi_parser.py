from collections import defaultdict
from typing import Dict, List, Tuple
import mido
from config import MOTORS
from models import NoteEvent
InstrumentKey = Tuple[int, int]
GM_NAMES = [
"Acoustic Grand Piano","Bright Acoustic Piano","Electric Grand Piano","Honky-tonk Piano","Electric Piano 1","Electric Piano 2","Harpsichord","Clavi",
"Celesta","Glockenspiel","Music Box","Vibraphone","Marimba","Xylophone","Tubular Bells","Dulcimer","Drawbar Organ","Percussive Organ","Rock Organ","Church Organ","Reed Organ","Accordion","Harmonica","Tango Accordion",
"Acoustic Guitar (nylon)","Acoustic Guitar (steel)","Electric Guitar (jazz)","Electric Guitar (clean)","Electric Guitar (muted)","Overdriven Guitar","Distortion Guitar","Guitar harmonics",
"Acoustic Bass","Electric Bass (finger)","Electric Bass (pick)","Fretless Bass","Slap Bass 1","Slap Bass 2","Synth Bass 1","Synth Bass 2","Violin","Viola","Cello","Contrabass","Tremolo Strings","Pizzicato Strings","Orchestral Harp","Timpani",
"String Ensemble 1","String Ensemble 2","SynthStrings 1","SynthStrings 2","Choir Aahs","Voice Oohs","Synth Voice","Orchestra Hit","Trumpet","Trombone","Tuba","Muted Trumpet","French Horn","Brass Section","SynthBrass 1","SynthBrass 2",
"Soprano Sax","Alto Sax","Tenor Sax","Baritone Sax","Oboe","English Horn","Bassoon","Clarinet","Piccolo","Flute","Recorder","Pan Flute","Blown Bottle","Shakuhachi","Whistle","Ocarina",
"Lead 1 (square)","Lead 2 (sawtooth)","Lead 3 (calliope)","Lead 4 (chiff)","Lead 5 (charang)","Lead 6 (voice)","Lead 7 (fifths)","Lead 8 (bass+lead)",
"Pad 1 (new age)","Pad 2 (warm)","Pad 3 (polysynth)","Pad 4 (choir)","Pad 5 (bowed)","Pad 6 (metallic)","Pad 7 (halo)","Pad 8 (sweep)",
"FX 1 (rain)","FX 2 (soundtrack)","FX 3 (crystal)","FX 4 (atmosphere)","FX 5 (brightness)","FX 6 (goblins)","FX 7 (echoes)","FX 8 (sci-fi)",
"Sitar","Banjo","Shamisen","Koto","Kalimba","Bag pipe","Fiddle","Shanai","Tinkle Bell","Agogo","Steel Drums","Woodblock","Taiko Drum","Melodic Tom","Synth Drum","Reverse Cymbal",
"Guitar Fret Noise","Breath Noise","Seashore","Bird Tweet","Telephone Ring","Helicopter","Applause","Gunshot"]
def instrument_name(channel:int, program:int)->str:
    if channel == 9: return f"Ch {channel+1} - Drums"
    return f"Ch {channel+1} - {GM_NAMES[program]}" if 0 <= program < len(GM_NAMES) else f"Ch {channel+1} - Program {program}"
class MidiParser:
    def __init__(self):
        self.events: List[NoteEvent] = []
        self.length_seconds = 0.0
        self.instrument_summary: Dict[InstrumentKey,int] = {}
        self.instrument_first_start: Dict[InstrumentKey,float] = {}
        self.runtime_assignments: Dict[InstrumentKey, Tuple[str, List[int]]] = {}
    def load(self,path:str,motor_count:int=MOTORS):
        self.events = self._extract_events(mido.MidiFile(path))
        self.length_seconds = max((e.end for e in self.events), default=0.0)
        self._build_instrument_summary(); self.auto_assign_instruments(motor_count)
    def _extract_events(self,midi:mido.MidiFile)->List[NoteEvent]:
        merged=mido.merge_tracks(midi.tracks); tempo=500000; current_time=0.0
        active: Dict[Tuple[int,int], List[Tuple[float,int,int]]] = {}
        current_program_by_channel: Dict[int,int] = defaultdict(int); result=[]
        for msg in merged:
            if msg.time: current_time += mido.tick2second(msg.time, midi.ticks_per_beat, tempo)
            if msg.type == 'set_tempo': tempo = msg.tempo; continue
            if msg.type == 'program_change': current_program_by_channel[getattr(msg,'channel',0)] = getattr(msg,'program',0); continue
            if msg.type == 'note_on' and msg.velocity > 0:
                ch=getattr(msg,'channel',0); prog=current_program_by_channel[ch]
                active.setdefault((ch,msg.note), []).append((current_time,msg.velocity,prog)); continue
            if msg.type == 'note_off' or (msg.type == 'note_on' and msg.velocity == 0):
                ch=getattr(msg,'channel',0); stack=active.get((ch,msg.note))
                if stack:
                    start,vel,prog=stack.pop(0)
                    if not stack: active.pop((ch,msg.note),None)
                    result.append(NoteEvent(start=start,end=max(current_time,start+0.03),note=msg.note,velocity=vel,channel=ch,program=prog,instrument_name=instrument_name(ch,prog)))
        for (ch,note), pending in active.items():
            for start,vel,prog in pending:
                result.append(NoteEvent(start=start,end=start+0.12,note=note,velocity=vel,channel=ch,program=prog,instrument_name=instrument_name(ch,prog)))
        result.sort(key=lambda e:(e.start,e.note)); return result
    def _build_instrument_summary(self):
        self.instrument_summary.clear(); self.instrument_first_start.clear()
        for ev in self.events:
            key=(ev.channel, ev.program); self.instrument_summary[key]=self.instrument_summary.get(key,0)+1; self.instrument_first_start.setdefault(key, ev.start)
    def list_instruments(self)->List[dict]:
        keys=sorted(self.instrument_summary.keys(), key=lambda k:(-self.instrument_summary[k], self.instrument_first_start[k], k[0], k[1]))
        return [{"key":k,"channel":k[0],"program":k[1],"name":instrument_name(k[0],k[1]),"note_count":self.instrument_summary[k],"first_start":self.instrument_first_start[k]} for k in keys]
    def auto_assign_instruments(self,motor_count:int=MOTORS):
        instruments=self.list_instruments(); self.runtime_assignments.clear()
        if not instruments: return
        n=len(instruments); base=max(1,motor_count//n); rem=motor_count % n; start=0
        for idx,item in enumerate(instruments):
            size=base+(1 if idx < rem else 0); end=min(motor_count-1,start+size-1)
            if idx == n-1: end=motor_count-1
            motors=list(range(start,end+1)) or [min(motor_count-1, idx % motor_count)]
            self.runtime_assignments[item['key']] = (f"Inst {idx+1}", motors)
            start=end+1
            if start >= motor_count: start=motor_count-1
        self.apply_runtime_assignments(motor_count)
    def set_assignment(self,key:InstrumentKey,group_name:str,start_motor:int,end_motor:int,motor_count:int=MOTORS):
        s=max(0,min(motor_count-1,int(start_motor))); e=max(0,min(motor_count-1,int(end_motor)))
        if e < s: s,e=e,s
        self.runtime_assignments[key]=(group_name or 'Group', list(range(s,e+1)))
    def apply_runtime_assignments(self,motor_count:int=MOTORS):
        active_by_inst: Dict[InstrumentKey, Dict[int, NoteEvent]] = defaultdict(dict)
        for ev in self.events:
            key=(ev.channel,ev.program); group,motors=self.runtime_assignments.get(key,('Default',list(range(motor_count))))
            motors=[m for m in motors if 0 <= m < motor_count] or list(range(motor_count)); ev.group_name=group
            active=active_by_inst[key]
            for m in [m for m,a in active.items() if a.end <= ev.start]: active.pop(m,None)
            free=[m for m in motors if m not in active]
            motor=free[0] if free else min(active.keys(), key=lambda m: active[m].end)
            ev.motor=motor; active[motor]=ev
    def get_assignment_lines(self)->List[str]:
        lines=[]
        for item in self.list_instruments():
            key=item['key']; group,motors=self.runtime_assignments.get(key,('Unassigned',[]))
            mt='-'
            if motors: mt=f"{motors[0]}-{motors[-1]}" if motors == list(range(motors[0],motors[-1]+1)) else ','.join(map(str,motors))
            lines.append(f"{group} M{mt}: {item['name']} ({item['note_count']} nota)")
        return lines
