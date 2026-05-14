# Wiring Guide


## Arduino Nano + 8 A4988

| Motor | STEP | DIR |
|-------|------|-----|
|   0   | D2   | D3  |
|   1   | D4   | D5  |
|   2   | D6   | D7  |
|   3   | D8   | D9  |
|   4   | D10  | D11 |
|   5   | D12  | D13 |
|   6   | A0   | A1  |
|   7   | A2   | A3  |



Common ENABLE:
**************************************************************
A4 -> all A4988 ENABLE pins
**************************************************************



A4988 ENABLE logic:
**************************************************************
LOW  = enabled
HIGH = disabled
**************************************************************





## Grounding

All GND lines must share a common reference:
**************************************************************
Power supply GND
    ├── A4988 VMOT GND
    ├── A4988 logic GND
    └── Arduino GND
**************************************************************
Use star ground. Do not pass motor current through Arduino.






## Capacitors

Add close to each A4988:
**************************************************************
100 uF - 470 uF electrolytic capacitor between VMOT and GND
100 nF ceramic capacitor between VMOT and GND
**************************************************************
