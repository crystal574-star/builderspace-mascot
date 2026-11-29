# 一起做：新成员入口

这是 BuilderSpace 社团吉祥物的仓库。目标和现状看 [README](README.md)；这里只讲怎么上手。

## 先看这几个

1. [README](README.md)：做的是什么、现在做到哪。
2. [docs/STATUS.md](docs/STATUS.md) 的最后几条：最近做了什么、哪些没验证。
3. [docs/TASKS.md](docs/TASKS.md)：四个工作包和各自的步骤清单。
4. [AGENTS.md](AGENTS.md)：项目的硬约束，人和 AI 助手都要遵守。

## 按你想做的事找文件夹

| 想做的事 | 去哪 | 需要什么 |
|---|---|---|
| 外壳建模、3D 打印 | [shell/](shell/) | Python 3.12（numpy、scipy、opencv、Pillow、trimesh、manifold3d），渲染要 Blender |
| 屏幕表情 | [preview/](preview/README.md) | 浏览器，Python 起一个本地服务 |
| 板子上的程序 | [firmware/](firmware/) | ESP-IDF 或 Arduino，ESP32-S3 和 C3 板 |
| 接线、采购、量尺寸 | [hardware/](hardware/)、[docs/PURCHASES.md](docs/PURCHASES.md)、[docs/SOP.md](docs/SOP.md) | 实物 |
| 角色、介绍内容 | [docs/MASTER_PLAN.md](docs/MASTER_PLAN.md)、[docs/TASKS.md](docs/TASKS.md) 的 D 包 | |

## 现在最缺人的地方

- 量实物：S3 板、2 寸屏、C3 板的长宽和孔位，外壳大小要靠这些数定。
- 试打印：外壳还没切片、没打印过，止口松紧和打印朝向都要试。
- 选音频零件：麦克风、功放、喇叭还没买。
- S3 固件：点亮屏幕、显示眼睛，还没开始。

## 怎么提交

1. 在 [docs/STATUS.md](docs/STATUS.md) 或群里说一声你要做哪块，避免两个人改同一处。
2. 从 `main` 拉一个自己的分支，做完开 Pull Request，不直接推 `main`。
3. 每次交付写清楚：改了什么、怎么运行、哪些试过、哪些没试、下一步。没有实物证据的写“待实测”。
4. 改了接线、引脚或尺寸，同一次提交里把图、配置和 `hardware/bom.csv` 一起改。
5. 不要上传密码、Wi-Fi 信息、个人对话和日志。本机的配置和中间文件放 `local/`（不入库）。STL 和 `.blend` 也不入库，用 `shell/tools/` 里的脚本生成。

## 已经定了、不用再讨论的

- 外形是社团 logo 里黄色那块拼图，只做这一块，轮廓照 logo 描。
- 外壳分前后两半，孔在打印时做出来。
- 屏幕表情沿用 EchoAgent 刘海 Bot 的风格（样式和配色还没选）。
- 固件先只做屏幕表情，语音和动作往后排。
