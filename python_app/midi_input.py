from typing import List, Optional
import mido
class MidiInputManager:
    def __init__(self): self.input_port=None; self.port_name:Optional[str]=None
    def list_ports(self)->List[str]:
        try: return mido.get_input_names()
        except Exception: return []
    def connect(self,port_name:str): self.disconnect(); self.input_port=mido.open_input(port_name); self.port_name=port_name
    def disconnect(self):
        if self.input_port is not None:
            try: self.input_port.close()
            except Exception: pass
        self.input_port=None; self.port_name=None
    def poll(self):
        if self.input_port is None: return []
        try: return list(self.input_port.iter_pending())
        except Exception: return []
