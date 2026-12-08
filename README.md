<h1 align="center">nust-em-lab-report</h1>

<p align="center">
  <img src="https://img.shields.io/badge/type-Agent_Skill-blue?style=flat-square" alt="type">
  <img src="https://img.shields.io/badge/format-SKILL.md-green?style=flat-square" alt="format">
  <img src="https://img.shields.io/badge/Python-3.x-3776AB?logo=python&logoColor=white&style=flat-square" alt="python">
  <img src="https://img.shields.io/badge/LaTeX-XeLaTeX-008080?logo=latex&logoColor=white&style=flat-square" alt="latex">
  <img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" alt="license">
  <img src="https://img.shields.io/badge/repo-AlicDanclic-black?logo=github&style=flat-square" alt="repo">
</p>

<p align="center">
  南京理工大学实验报告的 LaTeX 排版：A4 双面、页眉左姓名学号右课程名、图表按「节-序号」编号、八节骨架、xelatex 出 PDF。支持单人/双人封面与两种标题/编号样式。
</p>

<p align="center">
  <a href="https://github.com/AlicDanclic/nust-em-lab-report">https://github.com/AlicDanclic/nust-em-lab-report</a>
</p>

## 目录

- [效果预览](#效果预览)
- [功能](#功能)
- [安装](#安装)
- [快速上手](#快速上手)
- [样式变体](#样式变体)
- [目录结构](#目录结构)
- [贡献](#贡献)
- [许可证](#许可证)
- [致谢](#致谢)

---

## 效果预览

下面是 `examples/` 里实际编译出的页面（非示意图，来自 `report.pdf` 的截图）。

### 封面：单人版 / 双人版

<p align="center">
  <img src="examples/screenshots/cover-single.png" width="46%" alt="单人版封面">
  &nbsp;&nbsp;
  <img src="examples/screenshots/cover-dual.png" width="46%" alt="双人版封面">
</p>

单人版一行「作者 + 学号」；双人版两行「成员 + 学号」，各带自己的学号。日期用弹性填充压在封面底部，不会另开一页。

### 正文：图与并排子图

<p align="center">
  <img src="examples/screenshots/figures.png" width="60%" alt="图与子图">
</p>

`figure` + `subfigure` 并排方案，标题与编号为「图 1-1」「图 1-2」。

### 正文：公式与代码块

<p align="center">
  <img src="examples/screenshots/formulas-code.png" width="60%" alt="公式与代码">
</p>

行内公式、`\tag` 手写编号的单行公式、`align` 多行推导、`bmatrix` 矩阵，以及 `lstlisting` 代码块（行号、边框、标题在下方）。

### 正文：三种表格

<p align="center">
  <img src="examples/screenshots/tables.png" width="60%" alt="表格">
</p>

`booktabs` 三线表、`multirow` 合并单元格表、`tabularx` 自动换行长表。

## 功能

- 📐 **版式一次到位**：A4 双面、左右 25 mm 边距、1.25 倍行距、中英文字体分离
- 📄 **双面页眉**：单人「作者/课程名/节标题」，双人「课程名 + 两位作者分左右页」，无页眉横线
- 🔢 **编号规则**：图表「节-序号」（`1-1`）或「节.序号」（`1.1`），公式按节编号
- 📑 **八节骨架**：实验目的 / 内容 / 原理与说明 / 步骤 / 讨论 / 结论 / 安全说明 / 思考题
- 👥 **单人 / 双人封面**：列宽与行结构不同，脚本按 `--single` / `--dual` 生成
- 🎛 **两种样式变体**：节标题 `centered` / `numbered`，图表编号 `dash` / `dot`，用参数切换
- 🔤 **字体自动探测**：本机没有 SimSun / Times New Roman 时自动回退并提示，不让 xelatex 直接失败
- 🔁 **编译自动补遍**：按 `.log` 里的未解析引用数决定是否再跑，避免目录与 `\ref` 停在 `??`
- 📦 **模板只含格式**：四个 tex 合计约 250 行，纯排版命令与占位符，不含正文内容
- 🖨 **开箱示例**：`examples/` 里有一份完整可编译样例，含图、子图、公式、矩阵、代码、三种表

## 安装

### 前置要求

| 项 | 说明 |
|---|---|
| Python 3 | 脚本仅用标准库，无需 pip 安装 |
| xelatex | TeX Live 或 MiKTeX，**必须带 ctex 与中文字体**（pdflatex 一定失败） |
| 可选 matplotlib | 只有 `assets/polarization_waveforms.py` 需要 |

```bash
# 检查 xelatex 与中文字体
xelatex --version
fc-list :lang=zh | head -3
```

## 快速上手

### 第 1 步　生成骨架

```bash
# 双人版，字段全走命令行（可复现）
python3 scripts/make_report.py report --dual \
  --name 张三 --sid 000000000001 \
  --name2 李四 --sid2 000000000002 \
  --college 示例学院 --major 示例专业 --class 0000000000

# 单人版，缺的字段逐项询问
python3 scripts/make_report.py report --single

# 只看会写什么，不落盘
python3 scripts/make_report.py report --dual --check
```

产物：`report/{report,preamble,cover,section}.tex` + `figures/njust-banner.png`。

### 第 2 步　写内容

`section.tex` 只有八个小节标题，直接在小节下写正文。多实验时复制成 `section-2.tex`，在 `report.tex` 里多写一行 `\input`。

格式参考 `examples/demo-single/section.tex`：图、并排子图、单行/多行公式、矩阵、代码块、三线表、合并单元格表、自动换行表、嵌套列表、脚注都在里面。

### 第 3 步　编译

```bash
python3 scripts/build_report.py report          # 自动补遍（最多 5 遍）
python3 scripts/build_report.py report --clean  # 成功后清 .aux/.log/.toc
```

必须用 xelatex（ctex + fontspec）。完成标准：输出 `PDF: .../report.pdf (N KB)`，退出码 0。

## 样式变体

四门课实测的差异只有两处，用参数切换，模板本身不用改：

| 参数 | 取值 | 效果 |
|---|---|---|
| `--title-style` | `centered`（默认） | 节标题居中、无编号，小节「一、」 |
| | `numbered` | 节标题左对齐、带 `\thesection` 编号 |
| `--label-style` | `dash`（默认） | 图表编号 `1-1` |
| | `dot` | 图表编号 `1.1` |

另外两个参数：

- `--course` 课程名（进页眉与封面题目）
- `--section-title` 第一个实验的标题（默认「实验一」）

## 目录结构

```text
nust-em-lab-report/
├── SKILL.md                      保证什么 + 流程 + 样式变体 + 常见故障
├── scripts/
│   ├── make_report.py            生成骨架、填封面、字体探测、样式切换
│   └── build_report.py           编译、补遍、日志取错
├── assets/
│   ├── template/
│   │   ├── report.tex            编译入口
│   │   ├── preamble.tex          页面/字体/标题/编号/页眉/代码块样式
│   │   ├── cover.tex             封面与目录
│   │   ├── section.tex           八节骨架
│   │   └── figures/njust-banner.png
│   └── polarization_waveforms.py 极化波示例图（独立于排版流程）
├── references/format-specs.md    版式数值与四门课差异
└── examples/
    ├── demo-single/report.pdf    单人版完整示例
    ├── demo-dual/report.pdf      双人版完整示例
    └── screenshots/              README 用到的页面截图
```

## 常见故障

| 现象 | 原因 | 处理 |
|---|---|---|
| `fontspec error: font "SimSun" not found` | Linux 无 SimSun | 脚本自动回退并提示；也可用 `--cjk-font` 指定 |
| `! LaTeX Error: File 'figures/xxx.png' not found` | 图没放进 `report/figures/` | 拷图后重编译 |
| 图表编号是 `1.1` 但要 `1-1` | `--label-style` 选了 `dot` | 重新生成时用 `--label-style dash` |
| 目录或 `\ref` 出现 `??` | 只编译了 1 遍 | 跑 `build_report.py`，它会自动补遍 |
| 日期单独跑到第二页 | 封面空行是固定高度，表格多一行就溢出 | 模板已改为 `\vspace*{\fill}` 弹性填充 |
| 双人版页眉只有第一位作者 | 页眉没走注入的作者字段 | 用脚本重新生成，别手改 `preamble.tex` |

## 注意

面向南京理工大学实验报告版式，实测覆盖四门课（电磁场与电磁波 / 通信原理 / 通信系统 / 数字系统设计），差异只有标题样式与图表编号两处。八节结构以电磁场为准，其他课程可改小节标题，版式不受影响。没有实验数据时不要凭空生成内容。

---

## 贡献

欢迎提 Issue 与 PR。改动请先跑本技能自带的自检，保持 `SKILL.md` 的 description 在 1024 字符以内。

## 许可证

本项目采用 **MIT** 许可证，详见 [LICENSE](LICENSE)。

## 致谢

- [Agent Skills 规范](https://agentskills.io/specification)
- [shields.io](https://shields.io/) - 本页徽章来源
