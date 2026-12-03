// 练习用：在 Cirkit Designer 里，摸一下触摸模块，吉祥物就变开心；松手一秒多后变回来。
// 电路：示例“Crypto Price Tracker (with ESP32-S3)”，再加一个 TTP223 触摸模块。
// 这是模拟器里的练习程序，不是玩偶真机的程序。

#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ILI9341.h>

// 屏幕的线（和上一步一样）
#define TFT_CS    10
#define TFT_DC     9
#define TFT_RST   -1
#define TFT_SCLK  12
#define TFT_MOSI  11
#define TFT_MISO  13

// 触摸模块的 I/O 脚接在 S3 的 1 号脚上。被摸着时这根线是“高”，没摸时是“低”。
#define TOUCH_PIN  1

Adafruit_ILI9341 tft(TFT_CS, TFT_DC, TFT_RST);

const uint16_t BODY = 0xFC67;   // 身体的橙黄色
const uint16_t EYE  = 0x38C0;   // 眼睛的深棕色

const int EYE_Y = 92, EYE_W = 16, EYE_H = 46, LEFT_X = 128, RIGHT_X = 176;
const int OPEN = 0, CLOSED = 1, HAPPY = 2;

bool happy = false;
unsigned long happyUntil = 0;   // 开心到什么时候为止
unsigned long nextBlink = 3000; // 下一次眨眼的时间

void drawEyes(int mode) {
  // 先用身体的颜色把眼睛那一块盖掉，再画新的
  tft.fillRect(LEFT_X - 10, EYE_Y - 2, RIGHT_X + EYE_W - LEFT_X + 20, EYE_H + 4, BODY);
  for (int x : { LEFT_X, RIGHT_X }) {
    int cx = x + EYE_W / 2;
    if (mode == OPEN) {
      tft.fillRoundRect(x, EYE_Y, EYE_W, EYE_H, 8, EYE);
    } else if (mode == CLOSED) {
      tft.fillRoundRect(x, EYE_Y + EYE_H / 2 - 3, EYE_W, 6, 3, EYE);
    } else {
      // 开心：眼睛弯成拱形。画一个圆环，再盖掉下半边
      tft.fillCircle(cx, EYE_Y + 30, 14, EYE);
      tft.fillCircle(cx, EYE_Y + 30, 8, BODY);
      tft.fillRect(cx - 15, EYE_Y + 30, 30, 16, BODY);
    }
  }
}

void drawMouth(bool big) {
  int r = big ? 28 : 20;
  tft.fillRect(128, 132, 64, 62, BODY);
  tft.fillCircle(160, 158, r, EYE);                       // 实心圆
  tft.fillRect(160 - r - 2, 158 - r - 2, 2 * r + 4, r + 2, BODY);  // 盖掉上半边，剩下一个笑
}

void setup() {
  Serial.begin(115200);
  Serial.println("BuilderSpace mascot: touch test");

  pinMode(TOUCH_PIN, INPUT_PULLDOWN);   // 这根线用来“读”；没接东西时当作“低”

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
  if (digitalRead(TOUCH_PIN) == HIGH) happyUntil = now + 1200;   // 被摸着：再开心 1.2 秒

  bool wantHappy = now < happyUntil;
  if (wantHappy != happy) {
    happy = wantHappy;
    drawEyes(happy ? HAPPY : OPEN);
    drawMouth(happy);
    Serial.println(happy ? "touched: happy" : "back to normal");
    nextBlink = now + 3000;
  }

  if (!happy && now >= nextBlink) {    // 平时每 3 秒眨一次眼
    drawEyes(CLOSED);
    delay(160);
    drawEyes(OPEN);
    nextBlink = millis() + 3000;
    Serial.println("blink");
  }
  delay(20);
}
