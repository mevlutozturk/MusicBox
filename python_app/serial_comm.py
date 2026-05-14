import threading, time
from typing import List, Optional
try:
    import serial
    import serial.tools.list_ports
except ImportError:
    serial = None
from config import DEFAULT_BAUDRATE, MOTORS
class ArduinoSerial:
    def __init__(self):
        self.ser = None
        self.lock = threading.Lock()
        self.connected_port: Optional[str] = None
    def list_ports(self) -> List[str]:
        if serial is None: return []
        return [p.device for p in serial.tools.list_ports.comports()]
    def connect(self, port: str, baudrate: int = DEFAULT_BAUDRATE) -> None:
        if serial is None: raise RuntimeError("pyserial yüklü değil. Kur: pip install pyserial")
        self.disconnect(); self.ser = serial.Serial(port, baudrate=baudrate, timeout=0.1); self.connected_port=port; time.sleep(2.0)
        try: self.ser.reset_input_buffer()
        except Exception: pass
    def disconnect(self):
        with self.lock:
            if self.ser is not None:
                try: self.ser.close()
                except Exception: pass
            self.ser=None; self.connected_port=None
    def is_connected(self): return self.ser is not None and getattr(self.ser,"is_open",False)
    def send_note_on(self, motor:int, note:int, duration_ms:int): self._send(f"N {motor} {note} {duration_ms}\n")
    def send_note_off(self, motor:int): self._send(f"F {motor}\n")
    def panic(self, motors:int=MOTORS):
        for m in range(motors):
            try: self.send_note_off(m)
            except Exception: pass
        self._send("P\n")
    def _send(self,line:str):
        with self.lock:
            if not self.is_connected(): return
            self.ser.write(line.encode("ascii", errors="ignore")); self.ser.flush()
