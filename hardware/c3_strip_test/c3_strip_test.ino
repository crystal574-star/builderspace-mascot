// C3 灯带通电测试：5 种状态颜色轮播，只验证接线/颜色顺序，不解析 JSON。
// 板：ESP32-C3 SuperMini（ESP32C3 Dev Module，USB CDC On Boot = Enabled）
// 接线：灯带 5V->5V，GND->GND，DIN->GPIO4
#include <Adafruit_NeoPixel.h>
#define PIN 4
#define N   6   // 先只点亮 6 颗
Adafruit_NeoPixel strip(N, PIN, NEO_GRB + NEO_KHZ800);

struct S { const char* name; uint8_t r, g, b; };
S states[] = {
  {"listening", 255,255,255}, {"approval", 255,140,0},
  {"error", 255,0,0}, {"working", 0,0,255}, {"done", 0,255,0}
};

void setup() {
  Serial.begin(115200);
  strip.begin();
  strip.setBrightness(30);  // 先压低亮度，USB 带得动
}

void loop() {
  for (auto &s : states) {
    strip.fill(strip.Color(s.r, s.g, s.b));
    strip.show();
    Serial.printf("state=%s\n", s.name);
    delay(1500);
  }
}
