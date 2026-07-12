# 水墨分形 · WebGL

用 WebGL 复现 Fractal Explorer 2.02 的 `.FRS` 分形作品（《数学的美学世界》133 水墨系列）。

## 用法

直接用浏览器打开 `index.html`（无需服务器、无需构建）：

- **左侧文件树**：全部作品（362 个 FRS、104 个文件夹，内置于 `presets.js`），点击即渲染，支持搜索
  - 🟢 精确复现（自定义公式直译 GLSL）｜🟡 近似（FuncDisp 以恒等替代）｜⚪ 内置公式以 z²+c 兜底
- **渐变**：预设库（水墨/松烟/青花/黛山/朱砂/落霞/翡翠/深海）＋节点编辑器（点击色带添加节点、
  改色/移位/删除）＋随机渐变＋「流动」循环动画；随时可切回「原作」调色板
- **拖入任意 `.FRS`** → 动态编译渲染；**拖入 `.jpg`** → 右下角对照图
- 鼠标拖动平移、滚轮缩放；右侧面板可调密度/偏移/旋转/迭代数及全部公式参数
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
| `[Colors]` | `UFDensity` / `IterChanging`：有效调色板步进 ≈ UFDensity ÷ IterChanging（对照 133-14 拟合） |

133 水墨全系列 40 个文件均为 UF palette（type 99）、同族 Popcorn 公式，都可直接拖入渲染。

## 大图预览（发给 AI 前先缩小）

原目录 JPG 动辄 10–36MB，macOS 自带 `sips` 缩到 800px 只有 ~200KB：

```bash
sips -Z 800 --setProperty formatOptions 70 input.JPG --out preview.jpg
# 批量：
for f in *.JPG; do sips -Z 800 --setProperty formatOptions 70 "$f" --out "preview/${f%.*}_s.jpg"; done
```

颜色信息直接解析 `.FRS` 文本即可（脚本级，零成本），不需要视觉模型。
