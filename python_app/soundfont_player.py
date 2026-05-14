from typing import Optional
try:
    import fluidsynth
except ImportError:
    fluidsynth = None
class SoundFontPlayer:
    def __init__(self): self.fs=None; self.sfid: Optional[int]=None
    def start(self, driver: Optional[str]=None):
        if fluidsynth is None: raise RuntimeError("pyfluidsynth yüklü değil. Kur: pip install pyfluidsynth")
        if self.fs is not None: return
        self.fs = fluidsynth.Synth(); self.fs.start(driver=driver) if driver else self.fs.start()
    def load_sf2(self,path:str,bank:int=0,preset:int=0,channel:int=0):
        if self.fs is None: self.start()
        self.sfid=self.fs.sfload(path); self.fs.program_select(channel,self.sfid,bank,preset)
    def is_ready(self): return self.fs is not None and self.sfid is not None
    def note_on(self,note:int,velocity:int=100,channel:int=0):
        if self.is_ready(): self.fs.noteon(channel,note,max(1,min(127,velocity)))
    def note_off(self,note:int,channel:int=0):
        if self.is_ready(): self.fs.noteoff(channel,note)
    def stop_all(self,channel:int=0):
        if self.is_ready():
            for n in range(128): self.fs.noteoff(channel,n)
    def close(self):
        if self.fs is not None:
            try: self.fs.delete()
            except Exception: pass
        self.fs=None; self.sfid=None
