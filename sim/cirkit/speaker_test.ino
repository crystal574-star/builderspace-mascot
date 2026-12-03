// 练习用：在 Cirkit Designer 里，摸一下触摸模块，吉祥物变开心，同时蜂鸣喇叭响三声。
// 电路：示例“Crypto Price Tracker (with ESP32-S3)”，加一个 TTP223 触摸模块和一个 Piezo Speaker。
// 这是模拟器里的练习程序，不是玩偶真机的程序。真机用数字功放加喇叭放人声，这里只能发“嘀”。

#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ILI9341.h>

#define TFT_CS    10
#define TFT_DC     9
#define TFT_RST   -1
#define TFT_SCLK  12
#define TFT_MOSI  11
#define TFT_MISO  13
#define TOUCH_PIN  1     // 触摸模块的 I/O 接在 1 号脚
#define SPEAKER_PIN 2    // 喇叭的红线接在 2 号脚

Adafruit_ILI9341 tft(TFT_CS, TFT_DC, TFT_RST);

const uint16_t BODY = 0xFC67;
const uint16_t EYE  = 0x38C0;

const int EYE_Y = 92, EYE_W = 16, EYE_H = 46, LEFT_X = 128, RIGHT_X = 176;
const int OPEN = 0, CLOSED = 1, HAPPY = 2;

bool happy = false;
unsigned long happyUntil = 0;
unsigned long nextBlink = 3000;

void drawEyes(int mode) {
  tft.fillRect(LEFT_X - 10, EYE_Y - 2, RIGHT_X + EYE_W - LEFT_X + 20, EYE_H + 4, BODY);
  for (int x : { LEFT_X, RIGHT_X }) {
    int cx = x + EYE_W / 2;
    if (mode == OPEN) {
      tft.fillRoundRect(x, EYE_Y, EYE_W, EYE_H, 8, EYE);
    } else if (mode == CLOSED) {
      tft.fillRoundRect(x, EYE_Y + EYE_H / 2 - 3, EYE_W, 6, 3, EYE);
    } else {
      tft.fillCircle(cx, EYE_Y + 30, 14, EYE);
      tft.fillCircle(cx, EYE_Y + 30, 8, BODY);
      tft.fillRect(cx - 15, EYE_Y + 30, 30, 16, BODY);
    }
  }
}

void drawMouth(bool big) {
  int r = big ? 28 : 20;
  tft.fillRect(128, 132, 64, 62, BODY);
  tft.fillCircle(160, 158, r, EYE);
  tft.fillRect(160 - r - 2, 158 - r - 2, 2 * r + 4, r + 2, BODY);
}

// 三个越来越高的音。tone(脚, 频率, 毫秒) 让喇叭按这个频率响一小段
void chirp() {
  tone(SPEAKER_PIN, 880, 120);  delay(140);
  tone(SPEAKER_PIN, 1175, 120); delay(140);
  tone(SPEAKER_PIN, 1568, 220); delay(240);
  noTone(SPEAKER_PIN);
}

void setup() {
  Serial.begin(115200);
  Serial.println("BuilderSpace mascot: touch test");
  pinMode(TOUCH_PIN, INPUT_PULLDOWN);   // 这根线用来“读”
  pinMode(SPEAKER_PIN, OUTPUT);         // 这根线用来“写”
  pinMode(TFT_CS, OUTPUT); digitalWrite(TFT_CS, HIGH);
  pinMode(TFT_DC, OUTPUT);
  SPI.begin(TFT_SCLK, TFT_MISO, TFT_MOSI, TFT_CS);
  tft.begin(8000000);
  tft.setRotation(1);
  tft.fillScreen(ILI9341_BLACK);
  tft.fillRoundRect(70, 30, 180, 180, 56, BODY);
  drawEyes(OPEN);
  drawMouth(false);
  Serial.println("face is on screen, waiting for a touch");
}

void loop() {
  unsigned long now = millis();
  if (digitalRead(TOUCH_PIN) == HIGH) happyUntil = now + 1200;
  bool wantHappy = now < happyUntil;
  if (wantHappy != happy) {
    happy = wantHappy;
    drawEyes(happy ? HAPPY : OPEN);
    drawMouth(happy);
    Serial.println(happy ? "touched: happy" : "back to normal");
    if (happy) chirp();                 // 刚变开心的那一下，响三声
    nextBlink = millis() + 3000;
  }
  if (!happy && now >= nextBlink) {
    drawEyes(CLOSED);
    delay(160);
    drawEyes(OPEN);
    nextBlink = millis() + 3000;
    Serial.println("blink");
  }
  delay(20);
}
