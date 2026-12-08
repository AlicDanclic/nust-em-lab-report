---
name: nust-em-lab-report
description: 南京理工大学实验报告的 LaTeX 排版：A4 双面、页眉左姓名学号右课程名、图表按「节-序号」编号、八节骨架、xelatex 出 PDF。支持单人/双人封面与两种标题/编号样式。Use when 要排南理工实验报告的版式、要单人/双人封面、要把内容套进固定模板、或编译时报字体/编号/交叉引用错误。Do NOT use for 论文正文写作、其他学校格式、或没有实验数据时凭空生成内容。
---

# 南京理工大学 实验报告 LaTeX 排版

## 保证什么

同一套版式，换课程只改三个参数：

- A4、`twoside` 双面，左右 25 mm 边距
- 正文中文 SimSun / 英文 Times New Roman
- 页眉左页姓名学号、右页课程名，**无页眉横线**
- 图表编号「节号-序号」（`1-1`），公式 `\numberwithin` 到节
- 节标题居中无编号，小节渲染成「一、二、三」
- 页码居中

姓名、学号、学院、专业、班级一律从参数或交互取得，**脚本不编造**。

## 模板只含格式，不含内容

四个文件加起来 100 行左右，全部是排版命令与占位符：

| 文件 | 职责 |
|---|---|
| `report.tex` | 编译入口，串联三个 `\input` |
| `preamble.tex` | 页面 / 字体 / 标题 / 编号 / 页眉 / 宏包 |
| `cover.tex` | 校名图 + 题目 + 信息表 + 目录 |
| `section.tex` | 八个小节标题，**无正文占位符**，内容由你写 |

## 流程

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

完成标准：`grep -c "__[A-Z_0-9]+__" report/cover.tex` 返回 0。

### 第 2 步　写内容

`section.tex` 只有八个小节标题，直接在小节下写正文。八节顺序固定：

| 小节 | 小节 |
|---|---|
| 一、实验目的 | 五、讨论（数据分析 / 误差分析） |
| 二、实验内容 | 六、结论 |
| 三、实验原理与说明（仪器 / 原理） | 七、安全说明 |
| 四、实验步骤 | 八、思考题 |

多个实验就复制 `section.tex` 成 `section-2.tex`，在 `report.tex` 里多写一行 `\input`。

### 第 3 步　编译

```bash
python3 scripts/build_report.py report          # 自动补遍（最多 5 遍）
python3 scripts/build_report.py report --clean  # 成功后清 .aux/.log/.toc
```

必须用 xelatex（ctex + fontspec），pdflatex 会因中文字体失败。
「Reference undefined」是 warning，xelatex 照样返回 0，所以脚本按 `.log` 里的未解析引用数决定是否再跑，否则目录页码与 `\ref` 会停在 `??`。

完成标准：输出 `PDF: .../report.pdf (N KB)`，退出码 0。

## 改模板时的一条硬规则

**注释里不要写占位符 token。** `__COVER_TABLE__` 这类多行占位符若出现在 `%%` 注释行中，
替换后会把整段 LaTeX 代码塞进注释块，第一个未注释的行就会跑到 `\begin{document}` 之前，
编译直接失败。注释里用「信息表」「编号块」这样的中文说法指代，不要写字面 token。

`__AUTHOR_1__` / `__DATE__` 是单行文本，留在注释里无害。

## 样式变体

四门课实测的差异只有两处，用参数切换，模板本身不用改：

| 参数 | 取值 | 效果 |
|---|---|---|
| `--title-style` | `centered`（默认） | 节标题居中、无编号，小节「一、」 |
| | `numbered` | 节标题左对齐、带 `\thesection` 编号 |
| `--label-style` | `dash`（默认） | 图表编号 `1-1` |
| | `dot` | 图表编号 `1.1`（`\numberwithin`） |

另外两个参数：

- `--course` 课程名（进页眉与封面题目）
- `--section-title` 第一个实验的标题（默认「实验一」），写进 `section.tex`

页眉作者由脚本从姓名学号自动拼，双人版两位都写进页眉。

## 常见故障

| 现象 | 原因 | 处理 |
|---|---|---|
| `fontspec error: font "SimSun" not found` | Linux 无 SimSun | 脚本会自动回退并告知替换成的字体；想指定用 `--cjk-font` |
| `! LaTeX Error: File 'figures/xxx.png' not found` | 图没放进 `report/figures/` | 拷图后重编译 |
| 图表编号是 `1.1` 但要 `1-1` | `--label-style` 选了 `dot` | 重新生成时用 `--label-style dash` |
| 目录或 `\ref` 出现 `??` | 只编译了 1 遍 | 跑 `build_report.py`，它会自动补遍 |
| 双人版第二个学号少末位 | 学号列宽不足 | 模板已设 3.4 cm；改字号需同步加宽 |
| 双人版页眉只有第一位作者 | 页眉没走 `__HEADER_AUTHORS__` | 用脚本重新生成，别手改 `preamble.tex` |
| 改了正文但页眉姓名没变 | 页眉姓名在 `preamble.tex` | 同上，重新生成最省事 |

## 资源

| 路径 | 用途 |
|---|---|
| `scripts/make_report.py` | 生成骨架、填封面、字体探测、单人/双人、样式切换 |
| `scripts/build_report.py` | 编译、补遍、从日志提取 `! ...` 与行号 |
| `assets/template/` | 四个模板文件与校名图 |
| `references/format-specs.md` | 每个版式数值及其理由 |
| `assets/polarization_waveforms.py` | 极化波示例图（matplotlib，独立于排版流程） |
| `examples/demo-report/` | 已生成的完整示例：双人封面 + 八节骨架 + 图/表/公式/列表各一个，文字全是占位示例 |
