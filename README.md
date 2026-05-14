<<<<<<< HEAD
# Stepper MIDI Music Box

Arduino Nano, A4988 step motor sürücüleri, step motorlar, Python tabanlı MIDI oynatıcı, SoundFont destekli PC ses testi ve kamera tabanlı sanal piyano kontrolü içeren deneysel bir step motor müzik sistemidir.

Bu proje ile MIDI dosyalarını step motorlara çaldırabilir, MIDI içindeki enstrümanları runtime olarak farklı motor gruplarına atayabilir, SoundFont ile Arduino bağlı olmadan PC üzerinde test yapabilir, PC klavyesi veya MIDI klavye ile canlı çalabilir ve kamera üzerinden parmak hareketleriyle sanal piyano çalabilirsin.

> Not: Bu proje deneysel/DIY amaçlıdır. Step motorlar hoparlör değildir; ses, motor bobinleri ve mekanik titreşimlerden üretilir.

## Özellikler

- Python + Tkinter arayüz
- MIDI dosyası yükleme
- Piano-roll görselleştirme
- SoundFont `.sf2/.sf3` desteği
- Arduino Nano seri port haberleşmesi
- 8 adet step motor desteği
- A4988 sürücü desteği
- Ortak ENABLE pini ile boşta motor sürücülerini kapatma
- Motor pozisyon sayacı ile belirli adım aralığında ileri/geri çalışma
- Runtime enstrüman -> motor grubu atama
- PC klavyesi ile canlı çalma
- Harici MIDI klavye desteği
- IP Webcam `/shot.jpg` düşük gecikmeli görüntü girişi
- Bilgisayar kamerası veya telefon kamerası seçimi
- Perspektif düzeltmeli sanal piyano klavyesi
- Çoklu parmak algılama

## Proje Yapısı

```text
stepper-midi-music-box/
├── python_app/
│   ├── main.py
│   ├── app.py
│   ├── config.py
│   ├── models.py
│   ├── midi_parser.py
│   ├── playback.py
│   ├── renderer.py
│   ├── serial_comm.py
│   ├── soundfont_player.py
│   ├── keyboard_input.py
│   ├── midi_input.py
│   ├── vision_piano.py
│   └── keyboard_map.json
├── arduino/
│   └── stepper_music_nano_8_motor.ino
├── docs/
│   ├── wiring.md
│   ├── protocol.md
│   ├── vision_piano.md
│   └── troubleshooting.md
├── requirements.txt
├── README.md
├── LICENSE
└── .gitignore
```

## Donanım

- Arduino Nano
- 8 adet step motor
- 8 adet A4988 step motor sürücü
- Harici motor güç kaynağı
- Ortak ENABLE hattı
- USB seri bağlantı
- Opsiyonel: Android telefon + IP Webcam uygulaması

## Arduino Nano Pin Bağlantısı

| Motor | STEP | DIR |
|------:|------|-----|
| 0 | D2 | D3 |
| 1 | D4 | D5 |
| 2 | D6 | D7 |
| 3 | D8 | D9 |
| 4 | D10 | D11 |
| 5 | D12 | D13 |
| 6 | A0 | A1 |
| 7 | A2 | A3 |

Ortak ENABLE:

```text
A4 -> tüm A4988 ENABLE pinleri
```

A4988 ENABLE mantığı:

```text
LOW  = aktif
HIGH = pasif
```

## Seri Protokol

Python uygulaması Arduino'ya satır bazlı komut gönderir.

```text
N <motor> <note> <duration_ms>
F <motor>
P
R <motor> <limit>
```

Örnek:

```text
N 0 60 300
F 0
P
R 0 400
```

## Python Kurulum

Python 3.10+ önerilir.

```bash
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Paketleri kur:

```bash
pip install -r requirements.txt
```

## Çalıştırma

```bash
cd python_app
python main.py
```

Uygulama içinde:

1. `MIDI Aç`
2. `SF2 Aç`
3. Seri port seç
4. `Bağlan`
5. `Instrument Assign`
6. Enstrümanları motor gruplarına ata
7. `Oynat`

## Runtime Enstrüman Atama

MIDI dosyası yüklendikten sonra `Instrument Assign` penceresinden MIDI dosyasındaki gerçek enstrümanlar listelenir.

Örnek:

```text
Piano  -> Motor 0-3
Guitar -> Motor 4-5
Bass   -> Motor 6
Drums  -> Motor 7
```

Python seri porta doğrudan motor numarasını gönderir. Arduino tarafı enstrüman bilgisi bilmez.

## Vision Piano

Kamera tabanlı sanal piyano modülü, görüntü üzerinde belirlenen perspektifli alana sanal piyano klavyesi çizer.

Desteklenen kaynaklar:

- Bilgisayar kamerası
- IP Webcam `/shot.jpg`

IP Webcam örneği:

```text
http://192.168.1.100:8080/shot.jpg
```

Vision Config ekranından video kaynağı, kamera index, IP Webcam URL, başlangıç notası, beyaz tuş sayısı ve mirror ayarı yapılır.

## Motor İleri/Geri Pozisyon Mantığı

Motorlar açılışta `0` pozisyonunda kabul edilir.

Her gerçek step atıldığında pozisyon güncellenir:

```text
ileri yönde  +1
geri yönde   -1
```

Limit 400 ise:

```text
0 -> 400
400 -> 0
0 -> 400
400 -> 0
```

Nota değiştiğinde pozisyon sıfırlanmaz. Motor kaldığı yerden devam eder.

## Güvenlik

- A4988 akım limitini motoruna göre ayarla.
- VMOT hattına kondansatör ekle.
- Arduino 3.3V regülatöründen fazla yük çekme.
- Motor güç GND ve lojik GND ortak olmalı.
- Motor akımı Arduino üzerinden geçmemeli.
- A4988 sürücüleri soğutma gerektirebilir.

## Lisans

MIT License
=======
# MusicBox
# Stepper MIDI Music Box

Experimental stepper motor music system using:

- Arduino Nano
- A4988 stepper drivers
- Python MIDI player
- SoundFont playback
- Virtual piano vision control

The project can:

- Play MIDI files using stepper motors
- Assign MIDI instruments to motor groups at runtime
- Play notes from PC keyboard or MIDI keyboard
- Use a virtual piano with hand tracking
- Use PC webcam or Android phone camera (IP Webcam)

---

# Features

- MIDI file playback
- Piano-roll visualization
- Runtime instrument assignment
- Multi-motor support
- SoundFont support
- Arduino serial communication
- Perspective corrected virtual piano
- Multi-finger hand tracking
- Low-latency IP Webcam support

---

# Hardware

Tested hardware:

- Arduino Nano
- A4988 stepper drivers
- 8 stepper motors
- External motor power supply

---

# Wiring

See:

```text
docs/wiring.md
>>>>>>> f2926c2b2e1ca81bca9a241ec4a74ed8ccb158a4
