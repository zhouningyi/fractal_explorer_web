# 水墨分形 · WebGL

用 WebGL 复现 Fractal Explorer 2.02 的 `.FRS` 分形作品（《数学的美学世界》133 水墨系列）。

## 用法

直接用浏览器打开 `index.html`（无需服务器、无需构建）：

- **左侧文件树**：全部作品（362 个 FRS、104 个文件夹，内置于 `presets.js`），点击即渲染，支持搜索
  - 🟢 精确复现（自定义公式直译 GLSL）｜🟡 近似（FuncDisp 以恒等替代）｜⚪ 内置公式以 z²+c 兜底
- **渐变**：8 个精选预设显示为可点击色带（水墨/松烟/青花/黛山/朱砂/落霞/翡翠/深海）
  ＋**作品色带可视化下拉**（全部 FRS 调色板去重后约 190 种，展开后每条都是真实渐变条＋作品名，带搜索过滤，
  触发按钮显示当前选中色带预览）＋节点编辑器（点击色带加节点、改色/移位/删除）＋随机渐变＋「流动」循环动画；
  「原作」一键切回当前作品调色板
- **选中记忆**：当前选中的色带（预设/作品/自定义）随会话存入 localStorage，刷新后仍保持选中并高亮
- **公式可编辑**：右下 GLSL 公式文本框直接改（可用变量 `x, y, cr, ci, p1r..p4i`，函数 `sin/cos/tan/sqrt/atan/log/exp/sqr`），
  700ms 自动编译或 ⌘⏎/「应用」；编译失败保留上一个可用画面并提示错误；「还原原公式」一键回退
- **会话记忆**：最后打开的作品、视图、参数、渐变、编辑过的公式自动存入 localStorage，刷新即恢复
- **拖入任意 `.FRS`** → 动态编译渲染；**拖入 `.jpg`** → 右下角对照图
- 鼠标拖动平移、滚轮缩放；**↑/↓ 键跟随最近交互区域**：碰过文件树就上下切换作品，碰过色带（点色带/开下拉）
  就上下切换渐变（下拉展开时在过滤结果里走、收起时在「预设+作品」全序列里走）；右侧面板可调密度/偏移/旋转/迭代数及全部公式参数
- 「保存 PNG」导出当前画面

作品目录更新后重新生成文件树：

```bash
python3 build_presets.py   # 扫描 1-original → presets.js（排除 fe 202 软件目录）
```

## FRS 文件里有什么

`.FRS` 是 Fractal Explorer 的文本参数文件（INI 格式，CRLF，含 `\xa0` 空格），关键段：

| 段 | 内容 |
|---|---|
| `[UserFrm]` | Pascal 写的迭代公式（Popcorn 族：`x -= Σ pᵣ·sin(嵌套sin/cos)`），本页面直接翻译成 GLSL |
| `[Fractal]` | 视图（X/Y/W_Coord 为左上角+宽度）、旋转、参数 P1~P4、Julia 常数 PJ、BailOut、MaxIter |
| `[UF palette]` | 精确调色板节点（0..359 循环渐变）——**颜色不需要从图片提取** |
| `[Colors]` | 颜色映射规则（Playwright 全量对照校准，见下） |

颜色映射（用 165 对 FRS+JPG 逐像素比对逆向）：

- 调色板步进 = `UFDensity ÷ max(1, IterChanging)`，索引 = `(逃逸迭代数 + 2) × 步进 mod 360`
- `ColorOrder`（0..11）是 RGB 通道排列：`perm = CO % 6`，按 [RGB, RBG, GRB, GBR, BRG, BGR] 重排调色板（CO=0/1/5 三档共 140 对样本确认；CO≥6 样本少且 JPG 多与保存视图不符，沿用同规则）
- 校准效果：全量平均误差 71.1 → 64.5（/255·3 通道），86 改善 / 45 变差 / 34 持平；
  变差的多为作者保存 FRS 后又调整过视图/调色板再出图的作品

133 水墨全系列 40 个文件均为 UF palette（type 99）、同族 Popcorn 公式，都可直接拖入渲染。

## 大图预览（发给 AI 前先缩小）

原目录 JPG 动辄 10–36MB，macOS 自带 `sips` 缩到 800px 只有 ~200KB：

```bash
sips -Z 800 --setProperty formatOptions 70 input.JPG --out preview.jpg
# 批量：
for f in *.JPG; do sips -Z 800 --setProperty formatOptions 70 "$f" --out "preview/${f%.*}_s.jpg"; done
```

颜色信息直接解析 `.FRS` 文本即可（脚本级，零成本），不需要视觉模型。
