// 练习用：在 Cirkit Designer 里让屏幕先显示红、绿、蓝，再画出吉祥物的脸并眨眼。
// 配的是 Cirkit 的示例电路“Crypto Price Tracker (with ESP32-S3)”：一块 ESP32-S3 加一块 ILI9341 屏。
// 这是模拟器里的练习程序，不是玩偶真机的程序。

#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ILI9341.h>

// 屏幕的每根线接在 S3 的哪个脚上。数字要和画布上的连线一致。
#define TFT_CS    10   // 片选：告诉屏幕“轮到你听”
#define TFT_DC     9   // 区分这次传的是命令还是画面
#define TFT_RST   -1   // 复位：示例电路把它接在 S3 的 RST 上，程序不用管，所以写 -1
#define TFT_SCLK  12   // 时钟：打拍子
#define TFT_MOSI  11   // 数据：画面内容从这里过去
#define TFT_MISO  13   // 屏幕回话用的线，这里用不到

Adafruit_ILI9341 tft(TFT_CS, TFT_DC, TFT_RST);

// 颜色。屏幕用 16 位的数字表示一种颜色。
const uint16_t BODY = 0xFC67;   // 吉祥物身体的橙黄色
const uint16_t EYE  = 0x38C0;   // 眼睛的深棕色
const uint16_t BACK = ILI9341_BLACK;

// 眼睛的位置和大小（屏幕横放时是 320 × 240）
const int EYE_Y = 92, EYE_W = 16, EYE_H = 46, LEFT_X = 128, RIGHT_X = 176;

void showColor(uint16_t color, const char* name) {
  tft.fillScreen(color);
  tft.setTextSize(3);
  tft.setTextColor(ILI9341_WHITE);
  tft.setCursor(20, 20);
  tft.print(name);
  Serial.println(name);
  delay(1200);
}

void drawEyes(bool open) {
  // 先用身体的颜色把眼睛那一块盖掉，再画睁开或闭上的眼睛
  tft.fillRect(LEFT_X - 2, EYE_Y - 2, RIGHT_X + EYE_W - LEFT_X + 4, EYE_H + 4, BODY);
  if (open) {
    tft.fillRoundRect(LEFT_X, EYE_Y, EYE_W, EYE_H, 8, EYE);
    tft.fillRoundRect(RIGHT_X, EYE_Y, EYE_W, EYE_H, 8, EYE);
  } else {
    tft.fillRoundRect(LEFT_X, EYE_Y + EYE_H / 2 - 3, EYE_W, 6, 3, EYE);
    tft.fillRoundRect(RIGHT_X, EYE_Y + EYE_H / 2 - 3, EYE_W, 6, 3, EYE);
  }
}

void drawFace() {
  tft.fillScreen(BACK);
  tft.fillRoundRect(70, 30, 180, 180, 56, BODY);   // 身体
  drawEyes(true);
  // 嘴：画一个实心圆，再把上半边盖掉，剩下一个弯弯的笑
  tft.fillCircle(160, 158, 20, EYE);
  tft.fillRect(136, 136, 48, 22, BODY);
}

void setup() {
  Serial.begin(115200);
  Serial.println("BuilderSpace mascot: screen test");

  pinMode(TFT_CS, OUTPUT); digitalWrite(TFT_CS, HIGH);
  pinMode(TFT_DC, OUTPUT);
  SPI.begin(TFT_SCLK, TFT_MISO, TFT_MOSI, TFT_CS);   // 告诉 S3：SPI 用这几个脚

  tft.begin(8000000);
  tft.setRotation(1);                                // 横着放

  showColor(ILI9341_RED, "RED");
  showColor(ILI9341_GREEN, "GREEN");
  showColor(ILI9341_BLUE, "BLUE");
  drawFace();
  Serial.println("face is on screen");
}

void loop() {
  delay(3000);
  drawEyes(false);   // 眨眼：闭一下
  delay(160);
  drawEyes(true);
  Serial.println("blink");
}
