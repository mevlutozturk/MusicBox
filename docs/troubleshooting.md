# Troubleshooting

## Motor noise while idle

Use the A4988 ENABLE pin. Disable the drivers when no motor is active.

## Motor does not move

Check:

- Coil pair wiring
- VMOT supply
- A4988 Vref
- Common GND
- ENABLE pin level

## Wrong notes or missing notes

Check:

- MIDI instrument assignment
- Motor group ranges
- Serial port connection
- Baudrate 115200

## Vision latency

Avoid RTSP. Use IP Webcam:
************************************
http://PHONE_IP:8080/shot.jpg
************************************

## Vision detects wrong key

Recalibrate the four corners. Make sure click order is correct.
