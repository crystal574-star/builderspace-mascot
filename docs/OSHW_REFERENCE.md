# 开源硬件项目怎么组织设计：参考与我们照搬的做法

记录日期：2026-11-23（悉尼）。用户要求看 GitHub 上其他开源硬件项目是怎么做设计的，整理出一套框架，让这个项目更容易落地。这里是盘点和结论；我们自己的图纸在 [DESIGN](DESIGN.md)，操作清单在 [SOP](SOP.md)。

## 来源与证据边界

对下面每个仓库做了不带文件内容的浅克隆，只读了目录树和 README、LICENSE、BOM、文档索引这几类文本文件，没有运行其中任何代码。提交号是 2026-11-23 当天各仓库默认分支的最新提交。

没有打开的东西：所有 PDF、表格、压缩包和 KiCad/Altium 源文件的内容；各项目的 GitHub Release 附件；各项目的外部文档站和视频。标准类的条目（OSHWA、CERN-OHL、DIN SPEC 3105）读的是网页摘要，不是标准原文。

## 1. 看了哪些项目

| 项目 | 提交 | 是什么 | 许可 | 对我们最有用的一点 |
| --- | --- | --- | --- | --- |
| [stack-chan](https://github.com/stack-chan/stack-chan) | `48202f6` | 拿 M5Stack 屏幕当脸的小机器人 | Apache-2.0 | 和我们最像。顶层按学科分 `case/`、`schematics/`、`firmware/`、`docs/`；脸的规格写成文档加 JSON 格式，画布也是 320×240 |
| [xiaozhi-esp32](https://github.com/78/xiaozhi-esp32) | `92d400d` | ESP32 语音对话固件 | MIT | 一块板一个文件夹：`main/boards/<板名>/` 里放 `config.h`（全部引脚）、`config.json`、一个板级类。它的面包板参考板用的零件和我们的计划基本相同 |
| [ElectronBot](https://github.com/peng-zhihui/ElectronBot) | `8199270` | 桌面小机器人 | GPL-3.0 | 顶层目录直接编号：`1.Hardware`、`2.Firmware`、`3.Software`、`4.CAD-Model`、`5.Docs`、`6.Tests` |
| [sprig](https://github.com/hackclub/sprig) | `43419c1` | 学生社团做的掌机 | MIT | `BOM.md` 是一个简单列表；`ORDERING.md` 写下单参数；装配说明按硬件版本分 `v1.0.md`、`v1.1.md`，开头先教人认自己手里是哪一版 |
| [esp-box](https://github.com/espressif/esp-box) | `aae1b7a` | 乐鑫的 S3 语音开发套件 | Apache-2.0 | 文件名带版本和日期：`SCH_产品-板名_V1.1_20230808.pdf`；每个产品一份硬件概览（三视图、规格表、引脚图）和拆机教程 |
| [ZSWatch](https://github.com/ZSWatch/ZSWatch) | `49e9d63` | 开源智能手表 | GPL-3.0 | 原理图按功能分页（MCU、电源、外设、框图、版本历史）；图纸状态分 DRAFT → PRELIMINARY → CHECKED → RELEASED；制造文件不进仓库，由 CI 生成后挂到发布页 |
| [hackrf](https://github.com/greatscottgadgets/hackrf) | `8540a76` | 软件无线电 | 软件 GPL-2.0，硬件 CERN-OHL-P v2 | 一张硬件版本表 r1…r10，每版写改了什么、为什么改；硬件和软件分开授权 |
| [OpenCat](https://github.com/PetoiCamp/OpenCat) | `314a011` | 四足机器人固件 | MIT | `ModuleTests/` 里每个外设一个独立的小测试程序 |
| [SparkFun Thing Plus ESP32-S3](https://github.com/sparkfun/SparkFun_Thing_Plus_ESP32-S3) | `c9fc69f` | 开发板 | 硬件 CC BY-SA 4.0，代码 MIT | 厂商的标准模板：`Hardware/`、`Firmware/`、`Documents/`、`docs/`，README 固定四节 |
| [RoboEyes](https://github.com/FluxGarage/RoboEyes) | `0cacfa8` | 机器人眼睛动画库 | GPL-3.0 | 每个眼睛参数存“默认、当前、目标”三个值，画的时候朝目标值靠拢，表情切换自然就有过渡 |

Otto DIY 的两个仓库只有 Arduino 库，没有硬件文件；其中一个的 LICENSE 文件、README 徽章和 README 正文写了三种不同的许可，是要避免的反例。

## 2. 通用框架：一个开源硬件仓库的六大件

把上面的项目叠在一起，重复出现的是这六块，外加一条版本线：

| 大件 | 里面放什么 | 谁做得典型 |
| --- | --- | --- |
| 说明与许可 | README、LICENSE、怎么参与、变更记录 | 都有；hackrf 和 SparkFun 把硬件、代码分开授权 |
| 电子 | 原理图和电路板的源文件、导出的 PDF、制造文件、BOM、下单说明 | sprig、SparkFun、ZSWatch |
| 结构 | 可编辑的 CAD、STEP、STL，尺寸图，打印方向图 | stack-chan 每个零件一对 STEP 加 STL |
| 固件 | 源码，加上一块板一个文件夹的板级配置 | xiaozhi-esp32 |
| 文档 | 硬件概览、引脚图、接线图、按版本写的装配说明 | esp-box、sprig |
| 测试 | 每个外设一个小测试程序；出厂测试固件 | OpenCat、ZSWatch 的 `production_test/` |
| 版本线 | 标签、变更记录、硬件版本表 | hackrf、ZSWatch |

对应的目录骨架：

```text
README  LICENSE  变更记录
hardware/    电路源文件、BOM、下单说明
case/        每个零件的 STEP 和 STL
firmware/    源码 + boards/<板名>/{config.h, 板级代码, README}
docs/        图、硬件概览、按版本的装配说明
tests/       每个外设一个测试
```

我们在 [TASKS](TASKS.md) 里约定的目录（`hardware/`、`mechanical/`、`firmware/`、`validation/`、`docs/`）和这个骨架是一一对得上的，不需要改名。

## 3. 一个完整项目会交的十二类图纸，我们有哪些

| 类别 | 我们现在 | 什么时候补 |
| --- | --- | --- |
| 系统框图 | 有，BSM-D01，草案 | — |
| 面包板接线图 | 有，BSM-D02，草案 | 点屏后升“已实测” |
| 引脚图和引脚表 | 有，BSM-D03，草案；机器可读的那份（板级配置）还没有 | 建固件工程时 |
| BOM | 有，[hardware/bom.csv](../hardware/bom.csv) | 下单后填实价 |
| 版本历史 | 只有 STATUS 和提交记录，没有标签 | P1 验收通过时打第一个标签 |
| 结构：CAD、STEP、STL、尺寸图 | 只有包络图 BSM-D08，概念 | P5 |
| 按版本的照片装配说明 | 没有；SOP-04 只有文字 | 第一次接线时拍照补上 |
| 每个外设的测试程序 | 没有 | 点屏测试是第一个，写完留在仓库里 |
| 数据手册 | 没有文件夹，PURCHASES 里有官方链接 | 可以一直用链接 |
| 原理图源文件和 PDF | 没有 | P5 换洞洞板时 |
| 电路板布局 | 没有 | P7 选配 |
| 制造文件和下单说明 | 没有 | P7 选配 |

前五类是原型阶段就该有的，我们都有了草案。后面的随阶段补，不提前画。

## 4. 现在就照搬的八条

1. **顶层按学科分目录，每个目录一个 README。** 来自 stack-chan。
2. **一块板一个文件夹放板级配置。** 来自 xiaozhi-esp32。面包板样机（Rev A）和以后的洞洞板（Rev B）是两块“板”，各有一个文件夹，引脚全写在各自的 `config.h` 里。建议在 INTERFACES 约定的 `board/` 下面按板名再分一层，由总集成人建工程时决定。
3. **第一天就有文字版 BOM 和下单说明。** 来自 sprig。已经做了：`hardware/bom.csv` 加 PURCHASES。
4. **每个外设一个独立测试程序，写完留在仓库里。** 来自 OpenCat 和 SparkFun。屏幕、触摸、麦克风、喇叭各一个，以后换零件或排错时直接拿来跑。
5. **装配说明按硬件版本写，配编号照片。** 来自 sprig。
6. **打印件每个零件同时交 STEP 和 STL，带打印方向图和螺丝清单。** 来自 stack-chan。
7. **打标签，并维护一张硬件版本表，写清每次为什么改。** 来自 hackrf 和 ZSWatch。
8. **许可写清楚，LICENSE 文件和 README 说法一致。** Otto 是反例。

## 5. 原型阶段先不做的

- KiCad 自动导出流水线（KiBot）和交互式 BOM。没有电路板之前用不上。
- OSHWA 认证、Open Know-How 清单、DIN SPEC 3105 评审。成品要对外发布时再看。
- 独立的文档网站。GitHub 上直接看 Markdown 够用。
- 多板型构建矩阵、在线升级、发布分支流程。

## 6. 许可怎么选

看到的两种做法：

| 做法 | 例子 |
| --- | --- |
| 整个仓库一个许可 | stack-chan 和 esp-box 用 Apache-2.0；sprig 和 xiaozhi-esp32 用 MIT；ElectronBot 和 ZSWatch 用 GPL-3.0 |
| 硬件和代码分开 | hackrf：软件 GPL-2.0，硬件 CERN-OHL-P v2；SparkFun：硬件 CC BY-SA 4.0，代码 MIT |

我们的现状：仓库是公开的，但没有 LICENSE 文件。没有许可的公开仓库，别人看得到却没有被授权使用。另外，预览分支里的表情几何取自私有仓库 voice-agent，自己不拥有的内容不能由我们来授权。

所以选许可之前要先办两件事，都需要人来定，不由 agent 决定：向 voice-agent 的所有者确认表情能否公开以及用什么条件；由社团确认想不想让别人自由复用。定了之后，最省事的是整仓一个宽松许可；想把硬件和代码分开，就照 hackrf 或 SparkFun 的写法。

## 7. 最值得直接借的两个项目

**stack-chan**：形态最接近，值得通读它的 `case/README.md`（外壳怎么分零件、怎么写打印和螺丝说明）和 `docs/specs/face-asset.md`（脸怎么用眼睛中心、瞳孔半径、眼皮和嘴的尺寸来描述）。我们导出“视觉参数包”时可以对照它的字段。

**xiaozhi-esp32**：零件最接近。它的 `bread-compact-wifi-lcd` 参考板就是一块 S3 开发板加 ST7789 屏、数字麦克风和数字功放。BSM-D03 的音频引脚就是照它定的。P4 开始前，可以把它当成一份跑通过的接线和驱动参考；要不要用它的固件或服务不在这里决定，项目约束是不擅自换成另一套 AI 服务。

## 没核实的

- 各项目的发布附件和外部文档站没有看。
- 没有哪个仓库提交了带表头的 CSV 格式 BOM；ZSWatch 的 BOM 列名来自它的导出配置，不是实际文件。
- xiaozhi-esp32 的板型数量：数到 168 个 `config.json`，README 自己写的是 138 个目录、171 个变体，两个数没有对上。
- CERN-OHL 三个变体的区别来自网页摘要，没有读许可原文。
