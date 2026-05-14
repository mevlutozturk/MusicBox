#include <AccelStepper.h>
#include <math.h>

#define MOTORS 8
#define BAUDRATE 115200

#define USE_COMMON_ENABLE 1
#define COMMON_ENABLE_PIN A4

AccelStepper motors[MOTORS] = {
  AccelStepper(AccelStepper::DRIVER, 2, 3),
  AccelStepper(AccelStepper::DRIVER, 4, 5),
  AccelStepper(AccelStepper::DRIVER, 6, 7),
  AccelStepper(AccelStepper::DRIVER, 8, 9),
  AccelStepper(AccelStepper::DRIVER, 10, 11),
  AccelStepper(AccelStepper::DRIVER, 12, 13),
  AccelStepper(AccelStepper::DRIVER, A0, A1),
  AccelStepper(AccelStepper::DRIVER, A2, A3)
};

bool motorActive[MOTORS];
unsigned long noteEndTime[MOTORS];

float baseSpeed[MOTORS];

// Her motorun 0 noktasından itibaren anlık konumu
long motorStepPosition[MOTORS];

// Her motorun ileri yönde gideceği maksimum adım
long motorStepLimit[MOTORS] = {
  4000, 4000, 4000, 4000,
  4000, 4000, 4000, 4000
};

// +1 ileri, -1 geri
int directionState[MOTORS];

String inputLine = "";

float noteToFreq(int note) {
  return 440.0 * pow(2.0, ((float)note - 69.0) / 12.0);
}

float noteToSpeed(int note) {
  float freq = noteToFreq(note);

  while (freq < 80.0) freq *= 2.0;
  while (freq > 2500.0) freq *= 0.5;

  return freq;
}

bool anyMotorActive() {
  for (int i = 0; i < MOTORS; i++) {
    if (motorActive[i]) return true;
  }
  return false;
}

void updateEnableState() {
#if USE_COMMON_ENABLE
  digitalWrite(COMMON_ENABLE_PIN, anyMotorActive() ? LOW : HIGH);
#endif
}

void updateMotorDirectionByPosition(uint8_t m) {
  if (motorStepPosition[m] >= motorStepLimit[m]) {
    motorStepPosition[m] = motorStepLimit[m];
    directionState[m] = -1;
  }

  if (motorStepPosition[m] <= 0) {
    motorStepPosition[m] = 0;
    directionState[m] = 1;
  }

  motors[m].setSpeed(baseSpeed[m] * directionState[m]);
}

void noteOn(uint8_t m, int note, unsigned long durationMs) {
  if (m >= MOTORS) return;

  baseSpeed[m] = noteToSpeed(note);
  noteEndTime[m] = millis() + durationMs;
  motorActive[m] = true;

  // ÖNEMLİ:
  // motorStepPosition burada sıfırlanmıyor.
  // Motor kaldığı yerden devam ediyor.

  updateMotorDirectionByPosition(m);
  updateEnableState();
}

void noteOff(uint8_t m) {
  if (m >= MOTORS) return;

  motorActive[m] = false;
  noteEndTime[m] = 0;
  baseSpeed[m] = 0;

  motors[m].setSpeed(0);
  updateEnableState();
}

void panicAll() {
  for (int i = 0; i < MOTORS; i++) {
    motorActive[i] = false;
    noteEndTime[i] = 0;
    baseSpeed[i] = 0;
    motors[i].setSpeed(0);
  }

  updateEnableState();
}

void parseCommand(String cmd) {
  cmd.trim();
  if (cmd.length() == 0) return;

  char type = cmd.charAt(0);

  if (type == 'N') {
    int m, note;
    unsigned long dur;

    if (sscanf(cmd.c_str(), "N %d %d %lu", &m, &note, &dur) == 3) {
      if (m >= 0 && m < MOTORS) {
        noteOn((uint8_t)m, note, dur);
      }
    }
  }
  else if (type == 'F') {
    int m;

    if (sscanf(cmd.c_str(), "F %d", &m) == 1) {
      if (m >= 0 && m < MOTORS) {
        noteOff((uint8_t)m);
      }
    }
  }
  else if (type == 'P') {
    panicAll();
  }
  else if (type == 'R') {
    // R <motor> <limit>
    // Örnek: R 0 600
    int m;
    long limit;

    if (sscanf(cmd.c_str(), "R %d %ld", &m, &limit) == 2) {
      if (m >= 0 && m < MOTORS && limit > 0) {
        motorStepLimit[m] = limit;
        updateMotorDirectionByPosition((uint8_t)m);
      }
    }
  }
}

void handleSerial() {
  while (Serial.available()) {
    char c = Serial.read();

    if (c == '\n') {
      parseCommand(inputLine);
      inputLine = "";
    }
    else if (c != '\r') {
      inputLine += c;
    }
  }
}

void setup() {
  Serial.begin(BAUDRATE);

#if USE_COMMON_ENABLE
  pinMode(COMMON_ENABLE_PIN, OUTPUT);
  digitalWrite(COMMON_ENABLE_PIN, HIGH);
#endif

  for (int i = 0; i < MOTORS; i++) {
    motorActive[i] = false;
    noteEndTime[i] = 0;
    baseSpeed[i] = 0;

    // Açılışta tüm motorların konumu 0 kabul edilir
    motorStepPosition[i] = 0;

    // İlk hareket yönü ileri
    directionState[i] = 1;

    motors[i].setMaxSpeed(3000);
    motors[i].setSpeed(0);
  }

  Serial.println("READY");
}

void loop() {
  handleSerial();

  unsigned long now = millis();

  for (int i = 0; i < MOTORS; i++) {
    if (!motorActive[i]) continue;

    bool stepped = motors[i].runSpeed();

    if (stepped) {
      // Gerçek adım atıldıysa pozisyonu güncelle
      motorStepPosition[i] += directionState[i];

      // Limitlere göre yön değiştir
      if (motorStepPosition[i] >= motorStepLimit[i]) {
        motorStepPosition[i] = motorStepLimit[i];
        directionState[i] = -1;
        motors[i].setSpeed(baseSpeed[i] * directionState[i]);
      }
      else if (motorStepPosition[i] <= 0) {
        motorStepPosition[i] = 0;
        directionState[i] = 1;
        motors[i].setSpeed(baseSpeed[i] * directionState[i]);
      }
    }

    if (noteEndTime[i] != 0 && now >= noteEndTime[i]) {
      noteOff(i);
    }
  }
}
