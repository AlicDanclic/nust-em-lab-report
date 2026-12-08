# 南理工电磁场与电磁波实验报告 —— 版式规格

本文件是 `SKILL.md` 的补充参考，记录模板里每个排版决定的数值与理由。
当有人问「为什么是这个字号/页边距/编号」时查这里，不要凭记忆回答。

## 页面几何（`preamble.tex` 的 `\geometry`）

| 项 | 值 | 说明 |
| --- | --- | --- |
| 纸张 | A4，`twoside` | 双面打印，奇偶页页眉不同 |
| 左 / 右边距 | 25 mm | 双面装订留白对称 |
| 上 / 下边距 | 30 mm / 24 mm | 上部留给页眉（`headheight=20mm`、`headsep=20mm`） |
| 脚注区 | `footskip=20mm` | 页码在页脚居中 |
| `headrulewidth` | 0 pt | 此模板**不要**页眉横线，删掉会导致版式不符 |

## 字号表（`\zihao` 与用途）

| 位置 | 字号 | 命令 |
| --- | --- | --- |
| 封面课程名 | 初号 | `\zihao{0}` |
| 封面信息表 | 三号 | `\zihao{3}` |
| 目录标题 | 三号加粗居中 | `\zihao{3}\bfseries` |
| 节标题（实验一 …） | 二号加粗居中 | `\zihao{2}\bfseries` |
| 小节（一、实验目的） | 三号加粗 | `\zihao{3}\bfseries` |
| 小小节（3.1） | 小四加粗 | `\zihao{-4}\bfseries` |
| 页眉页脚 | 五号 | `\zihao{5}` |
| 图表标题 | 五号 | `\zihao{5}` |

## 编号规则

| 对象 | 形式 | 实现 |
| --- | --- | --- |
| 节 | 无编号，文字自带头（「实验一 …」） | `\titleformat{\section}{...}{}{0pt}{}` |
| 小节 | 一、二、三… | `\chinese{subsection}` |
| 小小节 | 1.1、1.2 | `\arabic{subsection}.\arabic{subsubsection}` |
| 公式 | (1)、(2)…按节重置 | `\numberwithin{equation}{section}` |
| 图 | 图 1-2 | `\renewcommand{\thefigure}{\thesection{}-\arabic{figure}}` |
| 表 | 表 1-2 | `\renewcommand{\thetable}{\thesection{}-\arabic{table}}` |

## 页眉（`fancyhdr`，按 `twoside` 的奇偶页键）

| 键 | 出现位置 | 内容 |
| --- | --- | --- |
| `LE` | 偶数页最左 | 学号 姓名 |
| `RO` | 奇数页最右 | 课程名 |
| `RE` | 偶数页最右 | `\leftmark`（当前节标题，由 `\sectionmark` 去掉编号） |
| `LO` | 奇数页最左 | 学号 姓名 |
| `C`（foot） | 全部 | 页码 |

`\renewcommand{\sectionmark}[1]{\markboth{#1}{#1}}` 的作用是让 `\leftmark` 只留下
节标题文字，不带「1.」前缀。

## 双人版封面列宽

单人版：`p{1.7cm}p{0.2cm}p{3.5cm}` ×2（组），共 6 列。
双人版：`p{1.7cm}p{0.2cm}p{3.1cm}` ×3（组），共 9 列，
作者行并排放两位姓名与两个学号（两个学号列各带 `\cline`），
并多一行「合作」列出两位姓名。加列后 `\multicolumn{7}` 与 `\cline{3-9}` 必须同步扩宽，
否则横线会错位——这是双人版最容易出错的地方。

## 行距与列表

- `\baselinestretch{1.25`}：1.25 倍行距更接近纸质报告的观感。
- `enumitem` 的 `wide, labelwidth=!, labelindent=0pt`：让「1.」「2.」与正文左对齐，
  而不是悬挂缩进，符合此模板原有观感。

## 字体

- 英文：`Times New Roman`（`\setmainfont`）。
- 中文：`SimSun`。Linux 上通常没有 SimSun，脚本会按
  `SimSun → Noto Serif CJK SC → Source Han Serif SC → FandolSong → WenQuanYi Zen Hei`
  顺序探测并替换，且把实际用到的字体名写进 `.tex`，避免编译时报 fontspec 错。

## 排障记录（实测踩到的 4 个坑）

安装后在本机（Ubuntu + TeX Live 2023）实跑单/双人版，遇到并已修掉：

| 现象 | 根因 | 修法 |
| --- | --- | --- |
| `fontspec: The font "Times New Roman" cannot be found` | 只探测了中文字体，英文主字体没探测 | `LATIN_FALLBACK_CHAIN`，优先 `Liberation Serif`（与 Times 公制兼容，行数与分页不变） |
| 字体探测返回空列表 | `fc-list family` 不带冒号时参数被忽略 | 改用 `fc-list ": family"`，并按 `:` 切分取中间字段 |
| 目录页码与 `\ref` 全是 `??` | 只编译 1 遍：`Reference undefined` 是 warning，退出码仍为 0 | `build_report.py` 按 log 里未解析引用条数决定是否再跑（最少 2 遍、最多 5 遍） |
| 双人版第二个学号少最后一位 | 3.1 cm 列宽容不下 12 位三号字学号 | 学号列加宽到 3.4 cm，标签列 1.5/1.4 cm |
| 双人版页眉只出现第一位作者 | 页眉只写了 `__SID_1__ __AUTHOR_1__` | 统一为 `__HEADER_AUTHORS__`，单人一位、双人两位 |

验收基线：单人有内容版 4 页 / 双人 5 页，A4（595×842 pt），
图表编号 `图 1-1`、`表 1-1`，`pdffonts` 显示全部字体已嵌入（emb=yes）。

## 四门课的实测差异（只有两处）

| 课 | 章节标题 | 图表编号 |
|---|---|---|
| 电磁场与电磁波实验 | 居中、无编号 | `1-1` |
| 通信原理实验 | 左对齐、带编号 | `1-1` |
| 通信系统实验 | 居中、无编号 | `1.1` |
| 数字系统设计 | 左对齐、带编号 | `1.1` |

对应参数：`--title-style centered|numbered`、`--label-style dash|dot`。
其余版式（页面几何、字体、页眉、目录、列表缩进）四门课完全相同。

## 八节结构不是格式，是骨架

电磁场这门固定八节（目的 / 内容 / 原理与说明 / 步骤 / 讨论 / 结论 / 安全说明 / 思考题）。
其他课程的小节标题不同（如通信原理是目的 / 器材 / 原理 / 步骤 / 分析与思考），
此时 `section.tex` 只当作格式样例，小节标题按课程要求改，版式不受影响。
