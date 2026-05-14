import json
from pathlib import Path
from typing import Dict, Optional, Set
DEFAULT_KEYMAP={"z":60,"s":61,"x":62,"d":63,"c":64,"v":65,"g":66,"b":67,"h":68,"n":69,"j":70,"m":71,",":72,"q":72,"2":73,"w":74,"3":75,"e":76,"r":77,"5":78,"t":79}
class KeyboardMapper:
    def __init__(self,config_path:str='keyboard_map.json'):
        self.config_path=Path(config_path); self.key_to_note:Dict[str,int]={}; self.load()
    def load(self):
        if self.config_path.exists():
            try:
                data=json.loads(self.config_path.read_text(encoding='utf-8')); self.key_to_note={str(k):int(v) for k,v in data.items()}; return
            except Exception: pass
        self.key_to_note=DEFAULT_KEYMAP.copy(); self.save()
    def save(self): self.config_path.write_text(json.dumps(self.key_to_note,ensure_ascii=False,indent=2),encoding='utf-8')
    def get_note(self,key:str)->Optional[int]: return self.key_to_note.get(key.lower())
class LiveKeyboardState:
    def __init__(self): self.pressed_keys:Set[str]=set()
    def press(self,key:str)->bool:
        key=key.lower()
        if key in self.pressed_keys: return False
        self.pressed_keys.add(key); return True
    def release(self,key:str)->bool:
        key=key.lower()
        if key in self.pressed_keys: self.pressed_keys.remove(key); return True
        return False
    def clear(self): self.pressed_keys.clear()
