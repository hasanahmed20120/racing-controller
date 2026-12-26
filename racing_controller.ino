
/*
  Racing Controller - ESP32 WROOM-32
  12 keys: W S A D L F H G E Q R SPACE
  1 button: MODE (toggle Bluetooth on/off)

  USB/Wired:  Serial at 115200 → run companion.py on PC
  Bluetooth:  BLE keyboard, connects to phone or PC
  LED (GPIO2) = ON when Bluetooth mode is active

  Wiring: each button between its GPIO pin and GND
  (INPUT_PULLUP is used — no resistors needed)
*/

#include <BleKeyboard.h>

// ── PIN ASSIGNMENTS ─────────────────────────────────────────────
#define PIN_W    16
#define PIN_S    17
#define PIN_A    18
#define PIN_D    19
#define PIN_L    21
#define PIN_F    22
#define PIN_H    23
#define PIN_G    25
#define PIN_E    26
#define PIN_Q    27
#define PIN_R    33
#define PIN_SPC  13
#define PIN_MODE 32
#define LED_BT   2

// ── GLOBALS ─────────────────────────────────────────────────────
BleKeyboard bleKeyboard("Racing Pad", "DIY", 100);

bool btMode = false;

struct Button {
  uint8_t       pin;
  char          key;
  bool          lastState;
  unsigned long lastDebounce;
  int           stableCount;
  bool          pendingState;
  bool          holdKey;
  unsigned long lastRepeat;
  bool          isHeld;
  bool          locked;
  unsigned long lockHighStart;
};

const unsigned long REPEAT_MS        = 15;
const unsigned long DEBOUNCE_MS      = 5;
const unsigned long DEBOUNCE_HOLD_MS = 60;
const int           STABLE_READS     = 3;
const unsigned long UNLOCK_MS        = 200;

Button btns[12] = {
  { PIN_W,   'w',  HIGH, 0, 0, HIGH, true,  0, false, false, 0 },
  { PIN_S,   's',  HIGH, 0, 0, HIGH, true,  0, false, false, 0 },
  { PIN_A,   'a',  HIGH, 0, 0, HIGH, true,  0, false, false, 0 },
  { PIN_D,   'd',  HIGH, 0, 0, HIGH, true,  0, false, false, 0 },
  { PIN_L,   'l',  HIGH, 0, 0, HIGH, true,  0, false, false, 0 },
  { PIN_F,   'f',  HIGH, 0, 0, HIGH, true,  0, false, false, 0 },
  { PIN_H,   'r',  HIGH, 0, 0, HIGH, true,  0, false, false, 0 },
  { PIN_G,   'e',  HIGH, 0, 0, HIGH, true,  0, false, false, 0 },
  { PIN_E,   'p',  HIGH, 0, 0, HIGH, true,  0, false, false, 0 },
  { PIN_Q,   'h',  HIGH, 0, 0, HIGH, true,  0, false, false, 0 },
  { PIN_R,   'q',  HIGH, 0, 0, HIGH, true,  0, false, false, 0 },
  { PIN_SPC, 'n',  HIGH, 0, 0, HIGH, true,  0, false, false, 0 },
};

bool          modeLastState    = HIGH;
unsigned long modeLastDebounce = 0;

// ── HELPERS ─────────────────────────────────────────────────────
void enableBT() {
  btMode = true;
  bleKeyboard.begin();
  digitalWrite(LED_BT, HIGH);
  Serial.println("BT_ON");
}

void disableBT() {
  btMode = false;
  digitalWrite(LED_BT, LOW);
  Serial.println("BT_OFF");
}

void sendKey(char key, bool pressed) {
  if (btMode) {
    if (!bleKeyboard.isConnected()) return;
    if (pressed) bleKeyboard.press(key);
    else         bleKeyboard.release(key);
  } else {
    Serial.print(pressed ? "P:" : "R:");
    Serial.println(key);
  }
}

void sendTap(char key) {
  if (btMode) {
    if (!bleKeyboard.isConnected()) return;
    bleKeyboard.press(key);
    delay(10);
    bleKeyboard.release(key);
  } else {
    Serial.print("T:");
    Serial.println(key);
  }
}

// ── SETUP ───────────────────────────────────────────────────────
void setup() {
  Serial.begin(115200);

  for (int i = 0; i < 12; i++) {
    pinMode(btns[i].pin, INPUT_PULLUP);
  }
  pinMode(PIN_MODE, INPUT_PULLUP);
  pinMode(LED_BT, OUTPUT);
  digitalWrite(LED_BT, LOW);

  delay(500);  // let pins settle before reading — avoids ghost press on boot
  Serial.println("READY");
}

// ── LOOP ────────────────────────────────────────────────────────
void loop() {
  unsigned long now = millis();

  // ── Mode button ──────────────────────────────────────────────
  bool modeRead = digitalRead(PIN_MODE);
  if (modeRead != modeLastState && (now - modeLastDebounce) > DEBOUNCE_MS) {
    modeLastDebounce = now;
    modeLastState    = modeRead;
    if (modeRead == LOW) {
      btMode ? disableBT() : enableBT();
    }
  }

  // ── Key buttons ──────────────────────────────────────────────
  for (int i = 0; i < 12; i++) {
    bool read = digitalRead(btns[i].pin);

    // ══════════════════════════════════════════════════════════
    // NON-HOLD keys: tap-and-lock
    // ══════════════════════════════════════════════════════════
    if (!btns[i].holdKey) {

      if (btns[i].locked) {
        if (read == HIGH) {
          if (btns[i].lockHighStart == 0) btns[i].lockHighStart = now;
          if ((now - btns[i].lockHighStart) >= UNLOCK_MS) {
            btns[i].locked        = false;
            btns[i].lockHighStart = 0;
            btns[i].lastState     = HIGH;
            btns[i].pendingState  = HIGH;
            btns[i].stableCount   = 0;
          }
        } else {
          btns[i].lockHighStart = 0;
        }
        continue;
      }

      if (read != btns[i].pendingState) {
        btns[i].pendingState = read;
        btns[i].stableCount  = 0;
        btns[i].lastDebounce = now;
      } else if ((now - btns[i].lastDebounce) > DEBOUNCE_MS) {
        btns[i].stableCount++;
        btns[i].lastDebounce = now;
        if (btns[i].stableCount >= STABLE_READS && read == LOW && btns[i].lastState == HIGH) {
          btns[i].lastState     = LOW;
          btns[i].stableCount   = 0;
          btns[i].locked        = true;
          btns[i].lockHighStart = 0;
          sendTap(btns[i].key);
        }
      }
      continue;
    }

    // ══════════════════════════════════════════════════════════
    // HOLD keys (W A S D E)
    // ══════════════════════════════════════════════════════════

    // NO instant isHeld kill — only debounced release can stop the hold
    // This prevents noise spikes from causing false releases

    unsigned long interval = (read == HIGH) ? DEBOUNCE_HOLD_MS : DEBOUNCE_MS;

    if (read != btns[i].pendingState) {
      btns[i].pendingState = read;
      btns[i].stableCount  = 0;
      btns[i].lastDebounce = now;
    } else if ((now - btns[i].lastDebounce) > interval) {
      btns[i].stableCount++;
      btns[i].lastDebounce = now;
      if (btns[i].stableCount >= STABLE_READS) {
        if (read == LOW)  btns[i].isHeld = true;
        if (read == HIGH) btns[i].isHeld = false;
        if (read != btns[i].lastState) {
          btns[i].lastState   = read;
          btns[i].stableCount = 0;
          sendKey(btns[i].key, read == LOW);
        }
      }
    }

    // Repeat while held
    if (btns[i].isHeld && (now - btns[i].lastRepeat) > REPEAT_MS) {
      btns[i].lastRepeat = now;
      sendKey(btns[i].key, true);
    }
  }
}
