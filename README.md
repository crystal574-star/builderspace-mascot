# BuilderSpace 社团吉祥物：完整项目协作入口

更新：2026-11-29（悉尼）。这是产品范围与协作约定，尚未实现的功能不代表已完成。外观已定为社团 logo 里黄色那块拼图，见下面“外观与外壳”。

GitHub 项目仓库：[crystal574-star/builderspace-mascot](https://github.com/crystal574-star/builderspace-mascot)。仓库只包含本玩偶项目；集成目标的外部源码不随仓库上传。

## 产品目标

完整版是一只具有社团外形、屏幕表情、触摸反应和语音交流能力的实体吉祥物。平时在桌面无线连接 echo-agent 帮用户做事；活动时可携带展示、互动并介绍 BuilderSpace。

第一阶段仍然只做屏幕表情：采购一块带 PSRAM 的 ESP32-S3 开发板，加一块约 2 英寸 SPI 彩屏，完成脸、眨眼、视线和表情切换。触摸、无线、echo、语音和活动样机按阶段增加。现有 C3 保留用于灯带实验；P4 在同一 S3 上评审音频组合，避免计划性换板。初次烧录可用 USB；日常数据通信采用 Wi-Fi，先用 USB 电源供电。身体动作、集成电池、蓝牙和批量生产是后续选配，不是当前第一阶段前置条件。

## 仓库里有什么

| 文件夹 | 内容 | 状态 |
|---|---|---|
| [shell/](shell/) | 外壳：`tools/` 是生成模型的脚本，`renders/` 是渲染图和摆放示意图，`drawings/` 是描线图，`archive/` 是作废的旧方案 | 进行中 |
| [preview/](preview/README.md) | 电脑上的屏幕表情预览（网页） | 能运行，样式待选 |
| [firmware/](firmware/) | 板子上跑的程序，目前只有 C3 灯带测试 | S3 固件还没开始 |
| [hardware/](hardware/) | 物料清单 `bom.csv`、接线图、引脚图、结构包络图 | 图是草案，未实测 |
| [docs/](docs/) | 计划、分工、接口、SOP、采购和进度记录；`review/` 是外观审核页源文件 | 持续更新 |
| [assets/](assets/) | 社团 logo 原图 | |

新来帮忙的人先看 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 外观与外壳（2026-11-29）

吉祥物的外形就是社团 logo 里**黄色那块拼图**，只做这一块；黑色那块不做。轮廓和两只竖条眼睛是从高清 logo 上直接描下来的，没有重画。之前的方糖、团子、软外套和两块拼图的方案都已作废，相关草图和脚本只留作记录。

![左边是 logo，右边是模型](shell/renders/yellow-vs-logo.jpg)

外壳是空心的，从中间最宽的一圈分成前后两半，后半带一圈止口和前半对位，用来 3D 打印后拼装。

![前后两半拉开](shell/renders/shell-exploded.jpg)

| 版本 | 大小 | 状态 |
|---|---|---|
| 外观模型和第一版空心壳 | 约 100 × 108 × 26 mm，壁厚 2.4 mm | 已完成，但按常见零件尺寸核算，装不下主板和屏幕 |
| 装零件的壳 | 约 140 × 151 × 38 mm | 进行中：眼睛做成窗口、屏幕贴在脸后面；喇叭孔、麦克风孔、USB 线缺口打印时做出来；零件绑在一块可拆的内托板上 |

![140 mm 时零件的摆放示意](shell/renders/layout-x1.4.png)

没做到、没验证的：

- 零件尺寸用的是常见值，主板、屏幕、C3 板都没量过实物；麦克风、功放、喇叭还没买，型号未定。
- 没切片，没打印过；止口的配合量、打印朝向和支撑都没试。
- 屏幕在前半壳上怎么固定还没做，要等量到屏幕板的尺寸。
- 能不能自己站稳没验证。

怎么重新生成（需要 Python 3.12，装有 numpy、scipy、opencv、Pillow、trimesh、manifold3d；中间文件放在不入库的 `local/d10/`）：

```sh
python -I shell/tools/trace_yellow.py assets/builderspace-logo-hires.webp shell/drawings/bsm-d10-piece.svg local/d10/overlay.png local/d10/yellow_outline.npz
python -I shell/tools/build_piece.py local/d10/yellow_outline.npz local/d10/mesh140.npz 0 1.4 38
python -I shell/tools/build_shell.py local/d10/mesh140.npz local/d10/shell140
python -I shell/tools/build_parts.py local/d10/mesh140.npz local/d10/shell140 local/d10/parts140 shell/renders/layout-x1.4.png
```

第二行的 `0 1.4 38` 是眼槽深度、放大倍数和厚度；不带这三个数就是 100 mm 的原始大小。STL 和 `.blend` 文件不入库，用上面的命令生成；渲染用 `shell/tools/blender_shell.py`。命令都从仓库根目录运行。每一步的决定和数字记在 [STATUS](docs/STATUS.md) 末尾。

外观审核页是 claude.ai 上的私有页面（只有仓库所有者能打开），源文件在 [docs/review/appearance-review.html](docs/review/appearance-review.html)。

## 电脑上的屏幕表情预览

P1 的电脑预览位于 [preview/](preview/README.md)，2026-11-19 起改用 EchoAgent 刘海 Bot 的表情：原版 11 张脸、5 种样式、4 种身形、8 套配色和动作，可在页面上切换对照；样式等尚待用户选定。从仓库根目录运行：

```sh
python3 -m http.server 8877 --bind 127.0.0.1 --directory preview
```

打开 http://127.0.0.1:8877 。这是纯本地演示，不连接 echo-agent；真实 S3 屏幕仍未验证。

## 下一步与项目约束

先读 [NEXT_STEPS](docs/NEXT_STEPS.md) 和 [评审决策](docs/REVIEW.md)。本仓库 [AGENTS.md](AGENTS.md) 是 agent 接手约束；其余 Markdown 是产品规划、接口草案和证据记录，不能代替代码或实测。目标是 O-Week 展示；当前社团对接人和预算待定。

## 完整版规划与协作文件

- [设计图纸集与讲解稿](docs/DESIGN.md)：八张图（系统、接线、引脚、供电、固件、状态、时序、结构）和一份讲给别人听的稿子。全部是草案，未在实物上验证。
- [规范化操作 SOP](docs/SOP.md)：买零件、验货、装环境、接线、烧录、改东西、验收的打勾清单。
- [开源硬件项目的做法参考](docs/OSHW_REFERENCE.md)：别的开源硬件仓库怎么组织图纸和文件，我们照搬哪些。
- [物料清单 bom.csv](hardware/bom.csv)：机器可读的清单，和 PURCHASES 对应。
- [EchoAgent Bot 表情、动态与样式全集](docs/ECHO_BOT_REFERENCE.md)：表情的来源盘点；预览已照它实现，用哪一套仍需用户选定。

- [完整版功能蓝图](docs/MASTER_PLAN.md)：用户确认的愿景、两种使用场景、全部模块与待决策项。
- [各阶段实现方案](docs/PHASES.md)：P1–P7 的顺序、依赖、步骤和验收；P1 屏幕优先。
- [分阶段购买清单](docs/PURCHASES.md)：已有物料、现在必买、后续采购门、预算和来源。

- [模块任务与分工](docs/TASKS.md)：工作边界、依赖、交付物、可转发的任务书。
- [接口约定](docs/INTERFACES.md)：各模块如何连接、状态定义、模拟与真实数据区分。
- [进度与交接记录](docs/STATUS.md)：证据、阻塞、决策和每次交接格式。

## 当前硬件

已有：ESP32-C3 ×6（测试程序按 ESP32-C3 SuperMini 写的，实物板型待核对）、WS2812 灯带、面包板、杜邦线、WS2812B 2020 灯珠 ×80。

用户 2026-11-27 告知 P1 采购已完成：带 8MB PSRAM 的 ESP32-S3 开发板一块、2.0 寸 240×320 ST7789 SPI 屏一块（通用板 GMT020-02）。是否就是清单里那两条 eBay 商品、到手价、订单号和到货日还没补，见 [bom.csv](hardware/bom.csv) 和 [PURCHASES](docs/PURCHASES.md)。麦克风、功放、喇叭尚未购买。

最终接线以到货的 S3 板和屏幕实物为准，不要提前把其他板子的引脚表写死。到货后先量板子和屏幕的长宽，外壳的大小要靠这两个数定。

## 资料和代码位置

本仓库有协作与评审文档、本地表情预览、外观和外壳的生成脚本（`shell/tools/`），尚未包含可构建的玩偶固件。真实屏幕与 echo 握手仍需分别验证。

原电脑的参考资料：

- `<参考源码目录>/echo-agent/`：设备协议、Python 模拟器、ESP32-S3/K151 参考固件、旧版整体规划。
- `<参考源码目录>/led-demo/`：ESP32-C3 彩虹灯实验，尚不是任务状态灯，也不是屏幕工程。

跨电脑交接时，除本目录外，一起传输所需参考源码，或由接收方取得对应版本。绝对路径只描述原电脑，不是新电脑可直接使用的路径。依赖版本和源码版本应记录在交接中；不要打包账号凭据或 Wi-Fi 密码。

## 开发协作方式

1. 采用四个工作包：A 总集成与固件、B 表情预览、C 电脑桥接、D 内容与角色。T0–T15 仅为子任务索引，每个模块一名交付负责人。
2. 每个执行者先读本文件、接口约定和对应任务，再在进度表中认领。
3. 每项任务使用独立分支或 worktree；多个 agent 不同时修改同一模块。Git 分支默认前缀 `codex/`。
4. 推荐目录是后续实现约定，并非已存在代码。首次创建共享工程、构建入口或共享头文件由总集成人负责。
5. 接口以 `docs/INTERFACES.md` 为准；需要变更时先提出差异，由总集成人统一更新，再同步受影响模块。
6. 交付包含代码、运行步骤和验收证据；总集成人完成合并和端到端验证，不能把各模块单独通过等同于整机完成。
7. 把代码和交接文件提交到同一仓库；不依赖某个聊天记忆才能继续工作。

## 完整版阶段顺序

P1 屏幕表情 → P2 触摸互动 → P3 无线与 echo 状态 → P4 语音与任务交互 → P5 活动接待与外形 → P6 稳定展示与成员交接。P7 身体动作、集成电池和独立运行按需开启。详见 PHASES。

外壳原本排在 P5，因为用户要先把外形和可打印的壳定下来，已提前开始；固件仍然优先交付 P1。现在可并行推进表情预览、外壳、社团内容和 echo 接口调查。未指定负责人，不表示已派发给其他 agent。

## 早期技术里程碑（保留原编号供交接）

- M0：电脑预览表情，确定视觉与屏幕布局。
- M1：真实 S3 屏幕显示脸和眨眼，脱离网络可运行。
- M2：真实屏幕经 Wi-Fi 接受手动演示状态，断线可恢复。
- M3：真实 echo agent 任务驱动屏幕，验证工作、等待、完成和失败。
- M4：装壳并做两小时展示测试，记录重启、断网和重连结果。

M2 是无线演示；M3 才是实际 echo 接入。M3 有主机兼容性风险，应在采购和制作复杂外壳前尽早验证。M0/M1 对应 P1，M2/M3 对应 P3，M4 是早期样机测试；这些 M 编号不包含完整版全部功能。
