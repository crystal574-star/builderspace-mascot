# 项目进度与交接

> 仓库身份（2026-11-19 用户确认）：目标是 `EdwinjJ1/voice-agent`（私有，EchoAgent 客户端）。本机副本在忽略目录 `local/echo-ref/voice-agent`，提交 `5f4735aa`（v0.1.108b2 之后一个合并）；本机已装 App 为 0.1.108b2。此前查的 `EdwinjJ1/echo-agent` 是它公开出去的设备协议与参考实现（Apache-2.0），不是另一个项目，但版本较旧（8aa4da2）；本文基于旧副本的调查结论需按新副本重新核对后才算数。本仓库不包含 voice-agent 的源码。

更新：2026-11-25（悉尼）。本表持续记录协作基线与真实交付。

## 当前优先事项

改为全部在 eBay 买（2026-11-25 再晚些）：用户看过账表后要求 P1 都在 eBay 上买。当晚在 eBay 澳洲站重新搜索并逐个看了商品图。屏幕改为 395329461983：悉尼发货，A$23.87 包邮，30 天可退；商品图上是 GMT020-02 VER1.1、排针已焊，但描述没写排针焊没焊，下单前要问卖家。主控板仍是 307145475327，A$19.98 包邮。合计 A$43.85，用户已确认买这一套，由用户自己下单，还没有订单号和到手价。eBay 上的微雪屏要 A$38.90，比 Amazon 贵；本地更便宜的 2.0 寸屏，商品图上排针都没焊。这块屏和“最省”那块是同一种通用板，BSM-D02、BSM-D08 和 p1-wiring.svg 到货后按实物重画；屏幕不带线，杜邦线的公母头要先核对。USB 数据线不计入 P1 金额。细节见 PURCHASES 的“11-25 改为全部在 eBay 买”。下面两段是当天较早的记录，屏幕的型号和渠道以本段为准。

免焊改动（2026-11-25 稍后）：用户说明自己是新手、不太会焊。屏幕因此从 eBay 通用屏改回带线的微雪 2inch LCD Module（Amazon AU，当天看到 A$24.55、有货，装箱含 PH2.0 8 针线）；主控板不变，商品图上排针已焊。合计 A$44.53，不含屏幕可能的运费。这是按用户的说明改的，待用户最后确认；仍未下单。BSM-D02、BSM-D08 重新适用。后面阶段的零件也按免焊来选，要求写在 PURCHASES 的“11-25 改为免焊买法”。下面这段是当天较早的记录，其中关于通用屏的部分已被本段取代。

采购决定（2026-11-25）：用户选定“最省”买法，即 eBay 兼容板 N16R8 加 eBay 通用 2.0 寸 ST7789 屏。尚未下单，没有订单号和到手价。当天复查了商品页：板子 307145475327 仍是 A$19.98 包邮；原先记的屏幕 287748924069 改成另收 A$8 运费，屏幕改用 366814018416（A$14.73 包邮），合计 A$34.71。这块屏背面丝印 GMT020-02-8P，引脚叫 BL、CS、DC、RST、SDA、SCL、VCC、GND，装箱只有模块、不带线，商品图上排针孔是空的，多半要自己焊排针。以上都来自商品页，没有实物。BSM-D02 接线图、BSM-D08 结构图和 p1-wiring.svg 是按微雪屏和官方板画的，到货后按实物重画。细节见 PURCHASES 的“已选买法与 11-25 复查”。

设计图纸与规范化操作（2026-11-23）：用户要求把设计画成图纸、把操作写成规范，并参考其他开源硬件项目的做法。新增 [DESIGN](DESIGN.md)（八张图和讲解稿）、[SOP](SOP.md)（七份操作清单）、`docs/design/` 两张 SVG、`hardware/bom.csv`；PURCHASES 补了 eBay 澳洲站的列表。全部是草案，硬件仍未购买，没有任何一张图在实物上验证过。分支 `codex/design-drawings-sop`，从 `codex/screen-expression-preview` 分出。

仓库可见性（2026-11-23 核对）：GitHub 接口返回本仓库是公开的（visibility=public），仓库里没有 LICENSE 文件。下面 11-19 的交接里写的是“本仓库目前私有”，与现状不符；`codex/screen-expression-preview` 分支上取自私有仓库 voice-agent 的表情几何已经在公开仓库里。是否已取得 voice-agent 所有者同意，待用户确认；未确认前不要把这条分支合进 `main`，也不要对外宣传预览。

排期（2026-11-23 核对）：NEXT_STEPS 里 11-23 这一格要交的两件事，P0 真实 echo 握手仍未做；S3 和屏幕的型号与采购草案已有（PURCHASES、bom.csv），等用户决定下单。

文档补充（2026-11-19）：四个工作包已写成按顺序可做的步骤清单，见 TASKS 的“四个工作包的可执行清单”；假设硬件已购的到货使用步骤见 PHASES 的 P1 小节。两处都是规划，硬件仍未购买。进展：B1 用户已审核旧预览并否定；C1 用户已提供目标仓库，身份已核对（见本页顶部）。仍在用户手里：A1 决定是否下单、D1 找社团对接人、在新预览里选定表情。本机已安装并登录 GitHub CLI。

C1 核对到的位置（voice-agent `5f4735aa`）：协议规范 `docs/device-protocol/`（v1，中英文）；模拟设备与迷你主机 `device/sim/`；ESP32-S3 参考固件骨架 `device/firmware/esp32s3/`（其说明写明没上过板子）；两边共用的测试会话 `device/fixtures/usb-session.json`；Mac 端 `Sources/EchoDevice`。协议和握手细节尚未按新副本重读，参考测试未在新副本上重跑，真实握手仍未做。

买前准备（2026-11-19）：P1 候选接线图已画（`docs/p1-wiring.svg`，脚位对过官方 v1.1 排针表，未在实物上验证）。本机已有 ESP-IDF v5.4.1，官方 hello_world 对 `esp32s3`、Octal PSRAM、8MB Flash 编译通过，未烧录。PURCHASES 补了下单前核对项和澳洲渠道。`firmware/` 目录仍未建立。

表情改版（2026-11-19）：用户看过旧预览后明确要求“用 Echo Agent 仓库里的表情，不要用这个”，并要求重做页面设计。`preview/` 已按 voice-agent 的 Bot 源码重写：原版 11 张脸、5 种样式、4 种身形、8 套配色和动作规则，页面改成深色。样式、平时的脸、配色、身形、画面构图都做成可选，没有替用户定稿；listening、failed、offline 三态原版没有，页面上标为“提议”，等用户确认。旧的自绘表情已删除。

设计纠正（2026-11-18，仍有效）：任何后续设计先沟通确认。参考盘点见 ECHO_BOT_REFERENCE。

目标：用户确认 O-Week 展示，暂按下一届 2027 年 2 月主场次倒排；具体摊位日待定。社团对接人和预算均未确认。

四个工作包 A 固件/集成、B 表情、C 桥接、D 内容/角色均待认领。T 编号是子任务而非岗位。

本次补充：参考协议测试重新运行，23 项中 22 项通过、1 项跳过；读取参考协议与 sim/probe 源码，确认 App 0.1.107b5 的二进制包含 ECHO_DEVICE_PORT；尚未实测真实握手。详见 REVIEW。下一步是 P0 真实握手与 P1 本地表情预览并行，不是重写协议。

## 已知进度与证据范围

| 项目 | 状态 | 说明 |
| --- | --- | --- |
| 产品核心 | 已确认 | 用户优先屏幕表情；先简单版本再优化；希望日常无线通信 |
| 完整愿景 | 用户已明确 | 社团吉祥物，有外形/表情/触摸/语音；桌面 echo 帮忙做事；活动展示并介绍社团 |
| 完整版蓝图与采购 | 规划文件已建立 | MASTER_PLAN、PHASES、PURCHASES；不是已购或已实现 |
| 现有材料 | 用户确认 | C3 ×6、灯带、面包板、杜邦线、散装灯珠 ×80 |
| 屏幕 | 尚未购买 | 候选 2 英寸 SPI 模块，待最终采购 |
| 新协作方案 | 文档已建立 | 已有规划、协作文件和电脑表情预览；不包含新固件实现 |
| Python 模拟器 | 原电脑已验证 | 上一轮 sim/probe 握手与六种在线状态切换成功；不是实际 echo 接入 |
| 参考协议测试 | 上一轮已运行 | 23 项测试中 22 项通过、1 项跳过；换电脑或改代码后重新验证 |
| C3 灯带程序 | 参考代码存在 | 彩虹灯实验；没有真实点亮或 echo 接入证据 |
| S3 屏幕固件 | 未开始 | 不把 K151/S3 参考固件视为此固件已完成 |
| Wi-Fi 演示 | 未开始 | 待桥接服务与固件 |
| 真实 echo 接入 | 未完成 | 需要验证本地 App 和虚拟设备接入；此前 UI 曾出现服务不可用，当前可用性待重新检查 |
| 外观设计 | 待收集 | 本目录未包含已确认的社团外观、CAD 或打印件；其他聊天中的素材需带入后核验 |

上一轮运行中的模拟器和 localhost 地址仅属于原电脑的进程状态，不能视为迁移后的交付物或保证现在仍在运行。

## 任务认领表

状态使用：未认领 / 进行中 / 待他人输入 / 待集成 / 待实测 / 已验收。

| 任务 | 负责人 | 状态 | 产物/证据 | 下一步 |
| --- | --- | --- | --- | --- |
| T0 总集成 | 待指定 | 未认领 | — | 建立工程与共享接口 |
| T1 表情预览 | B 包（2026-11-19 由 Claude 重写） | 待用户选定 | preview/ 改用 Echo Bot 原版表情；13 项模型测试通过；浏览器核对过各状态、样式和两种画面 | 用户选样式/脸/配色并确认三项提议；之后导出参数给固件 |
| T2 硬件采购 | 待指定 | 待用户下单 | PURCHASES 的核对项与渠道（11-23 补 eBay 澳洲站，11-25 复查；用户先选“最省”，后因不太会焊改为免焊买法，再要求都在 eBay 买）；hardware/bom.csv；docs/p1-wiring.svg；docs/design/pin-budget.svg | 用户已确认，按 PURCHASES 的“11-25 改为全部在 eBay 买”下单；下单前先问屏幕卖家排针焊没焊，下单后把订单型号和到手价写回 PURCHASES，bom.csv 状态改成 ordered |
| T3 屏幕驱动 | 待指定 | 未认领 | — | 等待 T0/T2 |
| T4 表情固件 | 待指定 | 未认领 | — | 等待 T1/T3 |
| T5 无线固件 | 待指定 | 未认领 | — | 对齐快照接口 |
| T6 电脑桥接 | 待指定 | 未认领 | — | 优先验证真实 echo 接入可行性 |
| T7 外壳 | 待指定 | 未认领 | — | 收集社团视觉与尺寸 |
| T8 整机验收 | 待指定 | 未认领 | — | 建立验收记录 |
| T9 触摸输入 | 待指定 | 未认领 | — | P2；先评估传感/材质 |
| T10 行为协调 | 待指定 | 未认领 | — | 定义互动优先级与取消 |
| T11 语音链路 | 待指定 | 未认领 | — | P4；评审当前 S3 的音频接口 |
| T12 社团内容 | 待指定 | 未认领 | — | 收集真实社团介绍/FAQ |
| T13 角色外观 | 待指定 | 未认领 | — | 概念、性格与材质待讨论 |
| T14 模式维护 | 待指定 | 未认领 | — | desk/event 边界与配置 |
| T15 供电部署 | 待指定 | 未认领 | — | 功耗、移动电源、现场依赖 |

## 当前关键决策

1. 完整目标包括角色外形、屏幕表情、触摸、语音、个人桌面协作和活动介绍；不能只记录屏幕阶段。
2. P1 改为采购带 PSRAM 的 S3 和屏幕，C3 留作灯带实验；P4 评审同一主控的音频方案。
3. P1→P2 触摸→P3 无线/echo→P4 语音→P5 活动与外形→P6 稳定交接；P7 动作等按需开启。
4. 真实 echo、无线演示和本地互动分别验收；第一阶段不做音频和动作，不代表完整版没有语音。
5. 活动模式与个人任务隔离；摸头不审批。活动首版暂按可携带主机规划，完全独立使用待决策。
6. 先一台验证，分阶段采购；购买门与预算见 PURCHASES。候选屏幕、引脚、供电和外壳尺寸需实物确认。

## 完整版阶段看板

| 阶段 | 状态 | 放行依据 |
| --- | --- | --- |
| P1 屏幕表情 | 电脑预览已改用 Echo Bot 表情，待用户选定；真机待做 | preview/；尚无屏幕和 S3，不能算整阶段完成 |
| P2 触摸 | 未开始 | P1 稳定、传感与材质确认 |
| P3 无线/echo | 未开始 | 真实源接入验证；demo 单独标记 |
| P4 语音 | 未开始 | 主机音频接口和最终硬件评审 |
| P5 活动/外形 | 未开始 | 内容、角色与现场依赖确认 |
| P6 稳定交接 | 未开始 | 整机与成员操作验收 |
| P7 选配升级 | 待决策 | 动作、集成电池、独立主机另立方案 |

## P1 电脑预览交接（2026-11-19 改版）

- 分支：`codex/screen-expression-preview`；文件：`preview/index.html`、`styles.css`、`face-model.js`、`app.js`、`test-model.cjs`、`README.md`。
- 来源：`EdwinjJ1/voice-agent` 提交 `5f4735aa` 的 `BotFaceGeometry.swift`、`NotchStyle.swift`、`NotchBotView.swift`、`docs/notch-bots.md`。脸的路径、种子算法、样式系数、身形、三段色、弹簧和节拍照搬；画法从 Core Animation 改成 Canvas。
- 功能：协议七态加原版的打瞌睡；5 种样式；8 张平时的脸；8 套配色；4 种身形；两种画面（整只 Bot、脸铺满屏幕）；眨眼、张望、呼吸、看鼠标、按压回弹、干活点头、招手或感叹号、做完了跳一下加三种特效；自动演示、暂停、全屏、导出 JSON；旁边按毫米显示实际大小。
- 不是原版的部分：listening（大眼加小横嘴）、failed（挤眼加小横嘴）、offline（横线眼加调暗）是用原版零件拼的提议；“脸铺满屏幕”是为玩偶屏幕加的构图；做完了改成原地跳（原版是从刘海跳出来）；特效尺寸按 320×240 缩过；整只 Bot 背后的那团颜色取自原版对话卡片。回声自己的护目镜形象、群聊轮流张嘴、换样式翻方块特效没有移植。
- 运行：根目录 `python3 -m http.server 8877 --bind 127.0.0.1 --directory preview`，打开 http://127.0.0.1:8877 。无依赖、无网络接口、无 echo 连接。
- 验证：`node --check` 两个脚本通过；`node --test preview/test-model.cjs` 13 项全过，其中种子、平时的脸、眨眼间隔、身形规则对的是 voice-agent 自己测试里的值。内置浏览器里看过：各状态在潮玩、贴纸、软糖、屏幕脸、像素下的画面，两种构图，招手与感叹号，三种完成特效，打瞌睡的 z，离线调暗；1280 宽和 375 宽布局无横向滚动，控制台无报错。
- 未验证：没有和原版 App 的实际画面逐像素比对；Safari、Chrome 之外的浏览器；全屏；系统“减少动态效果”只有代码处理；真实 ST7789 屏幕、S3 性能和颜色。像素样式和发光、渐变在 S3 上的开销未评估。
- 许可：表情几何来自私有仓库 voice-agent。写这条时记的是“本仓库目前私有、仅用户一人”；2026-11-23 核对发现仓库已是公开的，见本页“当前优先事项”。公开或对外分发需先取得 voice-agent 所有者同意，这一点待用户确认。
- 下一步：用户在预览里选定样式、平时的脸、配色、身形和构图，确认或修改三项提议；然后导出参数作为视觉参数包 v1，交给固件移植。

## 设计图纸与 SOP 交接（2026-11-23）

- 分支：`codex/design-drawings-sop`，基于 `codex/screen-expression-preview` 的 `c02d6d0`。电脑：Windows 11。
- 新文件：`docs/DESIGN.md`、`docs/SOP.md`、`docs/OSHW_REFERENCE.md`、`docs/design/pin-budget.svg`、`docs/design/mech-envelope.svg`、`hardware/bom.csv`。改动：PURCHASES、README、本文件。
- 图纸依据：乐鑫 DevKitC-1 v1.1 用户指南的 J1、J3 排针表；ESP-IDF 触摸通道表（GPIO1–14）；微雪 2inch LCD Module 页面（58×35mm、可视 40.8×30.6mm）；xiaozhi-esp32 的 `bread-compact-wifi-lcd/config.h`（音频脚）。都是 2026-11-23 读的网页或源码，不是实物。
- 验证：两张 SVG 在浏览器里看过，文字无重叠；DESIGN 里五段 Mermaid 用 mermaid 10.9.1 渲染通过；bom.csv 每行 11 列；这台 Windows 电脑上 `node --test preview/test-model.cjs` 13 项通过。
- 未验证：所有图都没有对过实物；GitHub 网页上的实际显示效果没看（未推送）；SOP 没有人照着走过；Windows 上未装 ESP-IDF 和 GitHub CLI。
- eBay：只读了搜索结果页，没有打开商品页；之后被 eBay 拦截，后续阶段零件没查。
- 下一步：用户选买法并下单；确认 voice-agent 授权和仓库许可；到货后按 SOP-02 量尺寸，把 BSM-D08 升到版本 B。

## 每次交接必须填写

```text
任务编号与负责人：
日期、电脑系统：
代码仓库/分支/提交号：
接口版本：
已完成的具体行为：
修改文件：
启动/编译/刷写步骤：
验证环境（模拟 / 真机 / 真实 echo）：
结果与证据文件：
尚未完成或尚未实测：
阻塞、需要谁提供什么：
下一位接手的第一步：
```

## 新接手者阅读顺序

根目录 README → INTERFACES → 本文件 → TASKS 中对应任务 → 该模块最近交接记录。缺少源代码、依赖或实物证据时如实登记，不从聊天印象补写“已完成”。

## 2026-11-26 采购与外观跟进
用户确认硬件仍未购买，要求继续整理采购并提供产品外观候选。原两条eBay链接本轮未能读取，A$43.85仍为历史报价；免焊状态待卖家确认。已整理A方糖/B团子/C软外套三种概念，未定稿、未建模。采购缺口、询问草稿及下一步详见PURCHASES末尾的2026-11-26记录。未下单、未付款、未联系卖家、未做硬件实测。


## 2026-11-27 采购完成与外观审核页
用户告知采购已完成；具体是哪两件商品、到手价、订单号和预计到货日还没给，bom.csv 的 P1-01、P1-02 已改成 ordered 并注明待补。外观审核做成了 claude.ai 上的私有页面：https://claude.ai/artifact/6LT5VYbnmLVWuf6YFnVfnG ，源文件 docs/review/appearance-review.html。页面放了 BSM-D09 概念图、表情预览链接、九项审核（外形方向、表情样式、配色、身形、构图、平时的脸、三个提议表情、外壳配色、名字），以及交流记录。选择、备注和留言存在该页面的云端数据库里，用户在别的设备登录同一账号可见。文档不一致待修：BSM-D09 图上 A 团子、B 方糖机器人，PURCHASES 11-26 段写成 A 方糖、B 团子。仓库本机副本从会话临时目录复制到 Documents\builderspace-mascot，工作区修改尚未提交或推送。

2026-11-28：用户否定 BSM-D09 平面概念图（appearance-concepts.svg），要求外形至少达到 11-26 渲染概念图的水平。审核页已改用该图，复制为 docs/design/mascot-concepts.png（来源 Documents\Codex\2026-11-26\w-x\outputs\builderspace-memory）。方案名以此图为准：A 方糖、B 团子、C 软外套。BSM-D09 不再作为外观候选。

2026-11-28（稍后）：用户提供社团 logo（一橙一黑两块亮面拼图块，各有两只竖条眼），存为 docs/design/builderspace-logo.jpg。审核页新增按 logo 做的拼图块玩偶 3D 模型（three.js r128，页面内实时渲染）：橙色前壳、黑色后盖、屏幕当脸显示奶油色竖条眼，可切全橙、全黑；估算宽约 110 mm、深约 45 mm，未建 CAD、未对实物尺寸。外形方向选项改为 Logo 拼图块 / A 方糖 / B 团子 / C 软外套，待用户选定。

2026-11-28（外形纠正）：用户否定单只花朵形玩偶，明确吉祥物就是 logo 的样子：两块拼图，橙色那块用 C3、没有屏幕，黑色那块用 S3、有屏幕；两块分开做，各自独立。高清 logo 存为 docs/design/builderspace-logo-hires.webp。轮廓用 docs/design/tools/trace_logo.py 从 logo 图上描出，Blender 源文件 docs/design/bsm-d10-puzzle-pair.blend（Cycles；橙色是带次表面散射的亮面琥珀色，黑色是亮面钢琴漆）。按 0.13 mm/像素暂定：橙约 130×139 mm，黑约 120×135 mm，厚约 40 mm；板子和屏幕能否装下未对实物核对。草稿渲染 docs/design/d10/pair-preview.png。正式图纸未画，审核页仍是旧模型，待用户确认后更新。

2026-11-28（两块独立拼图）：用户要求两块是各自独立、但能拼在一起的拼图。接缝改为设计出来的而不是照抄 logo 的重叠：一条平滑的接缝线，黑色那块带一个经典拼图凸头（圆头直径约 23 mm，脖子约 12 mm），橙色那块是对应的凹口，接缝留 0.4 mm 间隙；外轮廓仍是从 logo 描的。截面改成厚度均匀、边缘圆角约 6.5 mm 的板状（总厚约 40 mm），凸头不会变薄。尺寸暂定橙约 128×140 mm、黑约 123×135 mm。渲染 docs/design/d10/pair-apart.png（分开）与 pair-joined.png（拼合）。拼合只在模型里验证过，没有打印实物；板子、屏幕的装配未核对。脚本在 docs/design/tools/（build_pieces.py 里的高度图路径指向会话临时目录，换电脑要先重跑 trace_logo.py 并改路径）。

2026-11-28（改回简单图纸）：用户认为带凸头凹口的 Blender 版本太怪：每块拼图应该是单独、完整的个体，黑色不能比橙色少；要求先不用 Blender，先出分开摆放的简单图纸。已出 docs/design/bsm-d10-pieces-apart.svg（脚本 docs/design/tools/draw_pieces.py）：橙色轮廓描自 logo；黑色在 logo 里左侧被橙色挡住，用它可见的右半边按眼睛中线对称补全，面积与橙色相当（约 1.0）。暂定橙约 131×140 mm、黑约 139×135 mm。怎么拼在一起尚未定；之前的凸头方案和 d10 下两张渲染图已被否定，仅留作记录。

2026-11-28（能拼合的草图 C）：用户指出草图 A 的两块拼不起来。新图 docs/design/bsm-d10-pieces.svg（脚本 docs/design/tools/draw_sym.py，输入是 draw_pieces.py 第 5 个参数导出的 masks.npz）：接缝做成中心对称，黑色 = 橙色绕接缝中心转半圈，所以两块形状、面积完全相同（每块约 127×140 mm），各有一个凸起和一个凹口，互相嵌合，接缝约 0.5 mm。橙色保留 logo 的右上凸起当凸头，右下凸起改成了凹口，其余轮廓不变。已知问题：凹口旁各留下一个小尖角；拼合时黑色比橙色低约 21 mm；凸起没有细脖子，左右方向拉得开。仅为平面草图，未建模、未打印。

2026-11-28（草图 E，按用户回答重画）：用户否定草图 C 的拼法；问清后确定：两块在同一平面互相咬合、左右并排齐平，黑色是橙色的镜像。docs/design/bsm-d10-pieces.svg 已改为草图 E（脚本 docs/design/tools/draw_param.py，纯参数生成，不再从 logo 描轮廓）：每块是圆身加四个圆形凸起，黑色外轮廓为橙色左右翻转；接缝上每块各有一个圆头凸起（直径 20 mm，脖子约 8.7 mm，橙色在上、黑色在下）和对应凹口，接缝 0.5 mm。每块约 104×116 mm，面积比 1.00。草图 C、D 的脚本已删。未核对：S3 板和 2 寸屏能否避开伸进黑色那块的凸起；仅平面草图，未建模未打印。

- 2026-11-28 外观草图 F：用户看过草图 E 后说“太怪了，就是正儿八经完整的拼图，两个能拼在一起”。改成两块普通拼图：圆角方形（边长 90 mm，圆角 20 mm），头顶一个凸起，底边平；黑色朝橙色一边的凸起（圆头 20 mm，脖子约 13 mm）插进橙色的凹口，缝隙 0.5 mm；两块外侧各留一个凹口。黑色是橙色左右翻转，只有接缝一边不同。橙色约 90 × 112 mm，黑色约 112 × 112 mm。接合从 11-28 选的“两边互相咬合”改回了一凸一凹，待用户确认。图 `docs/design/bsm-d10-pieces.svg`，脚本 `docs/design/tools/draw_jigsaw.py`（取代 draw_param.py）。仍是平面草图，尺寸未对实物，未建模，未打印。

- 2026-11-28 外观草图 G：用户看过草图 F 后答复“先只画一块”“轮廓要像 logo 那样”。草图 F 的方正轮廓不采用。改成只画一块 logo 风格的拼图：圆身加圆形凸起（头顶一个、底下两只脚、右侧上下两片），左边一个标准凸起（圆头 21 mm，脖子约 13 mm），右边是对应的凹口，约 93 × 102 mm。凹口按“同样的一块放在右边 67 mm 处”切出，脚本核对过两块不重叠、缝隙约 0.5 mm。另一块怎么做（同形、镜像或别的）未定。图 `docs/design/bsm-d10-piece.svg`，脚本 `docs/design/tools/draw_piece.py`。轮廓是按 logo 的样子重画的，不是描的；平面草图，尺寸未对实物，未建模，未打印。

- 2026-11-28 外观草图 H：用户看过草图 G 后发来高清 logo，要求“照着黄色拼图做”。草图 G（按 logo 感觉重画的）不采用。改为直接从高清 logo 描出黄色那块的完整轮廓和两只眼睛，不做任何重画：约 100 × 108 mm（按整块宽约 100 mm 暂定），眼睛约 5.3 × 14.2 mm；平滑曲线与描出的边缘相差不超过约 0.4 mm。图 `docs/design/bsm-d10-piece.svg`，描线叠在 logo 上的核对图 `docs/design/bsm-d10-piece-overlay.jpg`，脚本 `docs/design/tools/trace_yellow.py`（取代 draw_piece.py）。黑色那块未做；平面草图，尺寸未对实物，未建模，未打印。

- 2026-11-29 黄色那块建模（BSM-D10）：用户看过草图 H 后要求“尽量跟 logo 一模一样，然后进行建模”，Blender 重新启用。轮廓和眼睛仍是从高清 logo 描的（`trace_yellow.py`，本次把右上角接缝起点的小尖角磨圆到半径 3 mm，其余不变）；`build_yellow.py` 把轮廓鼓成软垫一样的实体：整圈圆边，中间厚约 26 mm，窄处略薄（约 22 mm），眼睛是正面压进去约 2 mm 的槽；`blender_yellow.py` 在 Blender 里建材质（亮面橙色、边缘略黄、带透光感）、灯光和两个相机。源文件 `docs/design/bsm-d10-yellow.blend`，渲染 `docs/design/d10/yellow-front.png`、`yellow-angle.png`，与 logo 并排的对比图 `yellow-vs-logo.jpg`，实心网格 `yellow-solid.stl`（mm，封闭无破面，约 161 cm³）。约 100 × 108 × 26 mm；正面中心颜色渲染值 #FFA34A，logo 为 #FFAC4B。未做到的：logo 左下的亮斑和左上的白色反光是画出来的光效，渲染里只有普通高光。厚度 26 mm 是按观感定的，logo 是正面图看不出厚度。模型是实心的，没有掏空、没有分壳、没有 C3 板和走线的位置；背面与正面同形（无眼睛）。黑色那块未做。尺寸未对实物，未打印。重跑：`python -I docs/design/tools/trace_yellow.py docs/design/builderspace-logo-hires.webp docs/design/bsm-d10-piece.svg overlay.png outline.npz`，`python -I docs/design/tools/build_yellow.py outline.npz mesh.npz`，再在 Blender 里按 `blender_yellow.py` 开头的说明执行。

- 2026-11-29 黑色那块与两块拼合（BSM-D10）：用户确认黄色模型（“可以，做黑色”）。黑色那块同样从高清 logo 描出（`trace_black.py`）：外缘取 logo 剪影向内收 18 像素（去掉黑色周围的光晕），朝黄色的一边取黄色轮廓外扩 0.4 mm，所以两块的轮廓已在拼合位置上。黑色约 97 × 104 mm，面积是黄色的 0.87 倍（logo 里就是这个比例，没有补全）；左侧圆头宽 22.0 mm、脖子 19.7 mm，从正面或背面放进黄色凹口后左右拉不开；眼睛约 5.6 × 14.7 mm，比胶囊形更圆，做成与表面齐平的发光形状。实体由 `build_piece.py` 生成（取代 build_yellow.py，第三个参数是眼睛压入深度，黑色为 0），厚度同黄色，约 26 mm。Blender 场景 `blender_pieces.py`（取代 blender_yellow.py）：两块、材质、灯、两个相机；源文件 `docs/design/bsm-d10-pieces.blend`（bsm-d10-yellow.blend 已删，内容并入）。渲染在 `docs/design/d10/`：`both-joined`、`both-apart`、`both-angle`（png 和缩小的 jpg）、`both-vs-logo.jpg`；实心网格 `yellow-solid.stl`、`black-solid.stl`（mm，已在拼合位置）。描线和网格的中间文件放在不入库的 `local/d10/`。渲染改为后台无界面运行 Blender（`blender -b --factory-startup --python`），三张图约 1 分钟。
  云端审核页已更新（版本 5）：删掉 11-28 的旧 three.js 单只模型和 A/B/C 三个旧方向，换成现在两块拼图的渲染图；审核项改为黄色外形、黑色外形、整体大小，加上原有的屏幕表情各项。用户此前在该页看到旧模型并表示完全不接受，旧模型早已作废，是页面没更新。
  用户新要求（未开始）：外形确定后，按功能（语音识别、亮灯、屏幕等）做成可 3D 打印、分两半可拼装的外壳。现状：模型是实心的；麦克风、功放、喇叭未买、型号未定；屏幕 PCB 和 C3 板的尺寸未量；100 mm 宽、26 mm 厚能否装下零件未核对。

- 2026-11-29 只做黄色、空心壳（BSM-D10）：用户决定“只想要黄色的部分制作空心的版本，黑色的完全不要”。黑色那块撤掉：`trace_black.py`、`blender_pieces.py`、`bsm-d10-pieces.blend`、`d10/both-*`、`d10/black-solid.stl` 已删（上一条记录里提到的这些文件不再存在）；更早被否定的两块方案的脚本和图（build_pieces.py、draw_jigsaw.py、draw_pieces.py、trace_logo.py、bsm-d10-puzzle-pair.blend、d10/pair-*.png 等）仍留作记录。原先“橙色 C3 无屏幕、黑色 S3 带屏幕”的分工因此失效，已买的 S3 板和 2 寸屏放哪里未定。
  黄色空心壳由 `docs/design/tools/build_shell.py` 生成：内表面是外表面向内移 2.4 mm（实测 2.39–2.43），眼睛后面按眼槽深度向里鼓出，壁不变薄；外表面转弯比 2.4 mm 更紧的少数位置内表面会折叠，已就地松弛抹平。从中间平面（最宽的一圈）分成前后两半；台阶式止口：后半带一圈止口（高 2.0 mm、厚 1.1 mm），前半是对应的台阶，左右活动量 0.2 mm，止口上方留 0.3 mm。前半 100.1 × 107.9 × 12.9 mm，约 22.0 cm³；后半 × 14.9 mm，约 24.3 cm³；PLA 合计约 57 g。内部前后最宽约 21.0 mm，眼睛后面约 19.0 mm。两半都检查过是封闭实体、面朝向一致。输出：`docs/design/d10/yellow-shell-front.stl`、`yellow-shell-back.stl`（mm，装配位置，正面朝 +z）；渲染 `d10/shell-open`、`shell-exploded`、`shell-assembled`（png 和 jpg）；Blender 文件 `docs/design/bsm-d10-yellow-shell.blend`（脚本 `blender_shell.py`）。实心版 `d10/yellow-solid.stl` 保留。
  未做、未验证：没有螺丝柱、卡扣、磁铁位，两半只靠止口对位；没有主板、麦克风、功放、喇叭、灯的固定位，没有 USB 口和出线孔；止口配合量 0.2 mm 是按常见 FDM 经验取的，没打印验证；没切片，打印朝向和支撑没试；100 mm 宽是暂定，零件能否装下未核对；两半之间没做三维干涉检查，只是按等距偏移构造保证有间隙。审核页已更新到版本 6（只留黄色，加空心壳图，审核项去掉黑色、加“空心壳的分法”）。本会话已开启远程控制（用户输入 `claude remote-control`）。
  重跑：`python -I docs/design/tools/trace_yellow.py docs/design/builderspace-logo-hires.webp docs/design/bsm-d10-piece.svg local/d10/overlay.png local/d10/yellow_outline.npz`；`python -I docs/design/tools/build_piece.py local/d10/yellow_outline.npz local/d10/yellow_mesh.npz`；`python -I docs/design/tools/build_shell.py local/d10/yellow_mesh.npz local/d10/shell`。

- 2026-11-29 零件装得下吗（BSM-D10，估算）：用户问现在的空壳厚度够不够放零件、出声要不要开孔。用 `docs/design/tools/fit_check.py`（单个零件）和 `layout_check.py`（一起摆）按壳的实际内腔算，零件尺寸取常见值，都没量过实物：主板 S3 69 × 28 mm、屏幕板 60 × 36 mm（可显示 40.8 × 30.6，假设居中）、喇叭 Φ28、功放 19 × 18、麦克风 14 × 14；带排针再插杜邦线的板子按 26 mm 深算。结论：现在 100 × 108 × 26 mm（内腔最深 21 mm）放不下，宽 100 mm 时加厚到 44 mm 也排不开；整体放大 1.4 倍到约 140 × 151 × 36 mm（比例不变，内腔最深约 31 mm）全部放得下，示意图 `docs/design/d10/layout-x1.4.png`。各宽度下最薄能放下的厚度：120 mm 要 42，130 mm 要 41，140 mm 要 34，150 mm 要 33。
  给用户的建议（待确认，未动模型）：整体放大到 140 mm；两只眼睛做成窗口，屏幕贴在脸后面从窗口露出；喇叭孔、麦克风孔、USB 线缺口都在打印时做出来，不手钻，喇叭孔放背面；零件装在一块可拆的内托板上，托板和两半壳用螺丝固定；音频件还没买，建议 INMP441 麦克风、MAX98357A 功放、Φ28 mm 8Ω 喇叭，买排针已焊的。

- 2026-11-29 目录整理：为了找人一起做，仓库按用途重新分了文件夹，并合并进 `main`。对应关系：`docs/design/tools/` → `shell/tools/`（作废方案的脚本进 `shell/archive/`）；`docs/design/d10/` → `shell/renders/`（两块拼图的旧渲染进 `shell/archive/`）；`docs/design/bsm-d10-piece*` → `shell/drawings/`；logo → `assets/`；`docs/p1-wiring.svg`、`pin-budget.svg`、`mech-envelope.svg` → `hardware/`；`hardware/c3_strip_test/` → `firmware/c3_strip_test/`。本条之前的记录里写的还是旧路径，按这张对应表找。新增 `CONTRIBUTING.md`。
