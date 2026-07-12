# 水墨分形 · WebGL

用 WebGL 复现 Fractal Explorer 2.02 的 `.FRS` 分形作品（《数学的美学世界》133 水墨系列）。

一个产品四个模式（顶部标签切换，`index.html` 内嵌）：
- **分形浏览器**（下述主体，`index.html`）
- **反应扩散** — `gray-scott.html`，Gray-Scott 图灵斑图 WebGL2 实时模拟
- **奇怪吸引子** — `attractors.html`，2D 混沌映射的密度渲染（一次成形）
- **湍流** — `turbulence.html`，fBm 域扭曲 / 卷曲流，真正的流体/大理石/墨散质感（"形似"的假流体）
- **流体** — `fluid.html`，Stable Fluids 真解不可压缩 Navier-Stokes，鼠标搅动产生真实涡旋（"真实"的流体）

---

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
  700ms 自动编译或 ⌘⏎/「应用」；编译失败保留上一个可用画面并提示错误
- **顶部工具栏**：保存 · 另存为 · 保存 PNG · 还原 · 复位视图
  - **另存为**：新建快照（公式+渐变+参数+视图），**默认归属到当前作品所在文件夹**，显示在该文件夹下；
    同时导出自包含 `.fractal.json`（拖回页面即完整重现）
  - **保存**：更新当前正在编辑的快照（覆盖）；当前是内置作品时等同另存为
  - **还原**：正在编辑快照时→还原到该快照的保存点；内置作品时→还原到 FRS 原始状态
- **我的作品**：快照存 localStorage（刷新不丢，含"正在编辑哪个快照"的身份），可点击重载、删除；
  **左侧支持拖拽**把快照在文件夹间移动、拖到树顶「★ 我的作品」取消归类
- **会话记忆**：最后打开的作品、视图、参数、渐变、编辑过的公式自动存入 localStorage，刷新即恢复
- **拖入任意 `.FRS`** → 动态编译渲染；**拖入 `.jpg`** → 右下角对照图
- 鼠标拖动平移、滚轮缩放；**↑/↓ 键跟随最近交互区域**：碰过文件树就上下切换作品，碰过色带（点色带/开下拉）
  就上下切换渐变（下拉展开时在过滤结果里走、收起时在「预设+作品」全序列里走）；右侧面板可调密度/偏移/旋转/迭代数及全部公式参数
- **参数微调**：公式参数滑块默认以当前值为中心、半宽 ±2（步进 0.002）。标题旁「范围」按钮 ±2 / ±.5 / ±.1 / ±.02
  可收窄范围——越窄步进越细、小数位越多，方便精细微调；切换时以当前值重新居中，范围偏好随会话持久化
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

---

## gray-scott.html — 反应扩散图灵斑图

浏览器直接打开,无需服务器。这是一个 GPU 上的**反应扩散模拟**(和分形不同:它是随时间演化的动态系统,产生珊瑚/迷宫/斑点/波等图灵斑图)。

**原理**:两个浓度场 U、V 在 WebGL2 浮点纹理上双缓冲(ping-pong)迭代 Gray-Scott 方程:

```
∂u/∂t = Du·∇²u − u·v² + f·(1−u)
∂v/∂t = Dv·∇²v + u·v² − (f+k)·v
```

∇² 用 9 点拉普拉斯(正交 0.2、对角 0.05)。每帧跑若干次迭代。

**玩法**:
- **鼠标在画面上涂抹**注入 V,斑图从涂抹处生长;可切"擦除"
- **12 个预设**:珊瑚/分裂/斑点/迷宫/指纹/孤子/虫/波/空洞/混沌/滑行U…
- **f/k 参数图谱**:点击不同区域探索连续的斑图空间
- 中心/随机播种、清空、暂停/单步、保存 PNG、5 种调色板

**扩展点**(已实现 + 可继续加):
- ✅ **参数随空间渐变**:勾选后 f/k 沿屏幕平滑变化,一屏同时出现多种斑图类型
- ✅ 鼠标交互播种、参数图谱点选、多调色板
- 可继续加:对流项(让斑图流动)、各向异性扩散、图片/文字播种(斑图从形状长出)、录制 GIF

生成/测试:用 Playwright + swiftshader 软渲染验证(真实 GPU 快得多),随机播种约几百步即铺满全屏。

---

## attractors.html — 奇怪吸引子（混沌密度渲染）

浏览器直接打开。迭代一个简单的 2D 混沌映射,把几百万个落点的**密度**累积成一张图,1–2 秒"显影"到清晰终态(不需要实时演化)。都是相对小众、形态耐看的系统:

| 系统 | 形态 | 映射 |
|---|---|---|
| Clifford | 羽状蝴蝶丝缕 | x⁺=sin(a·y)+c·cos(a·x), y⁺=sin(b·x)+d·cos(b·y) |
| De Jong | 编织纹 | x⁺=sin(a·y)−cos(b·x), y⁺=sin(c·x)−cos(d·y) |
| Svensson | 光环花窗 | x⁺=d·sin(a·x)−sin(b·y), y⁺=c·cos(a·x)+cos(b·y) |
| Fractal Dream | 火焰缠绕 | x⁺=sin(b·y)+c·sin(b·x), y⁺=sin(a·x)+d·sin(a·y) |
| Hopalong | 密集贝壳漩涡 | x⁺=y−sign(x)·√\|b·x−c\|, y⁺=a−x |
| Gumowski-Mira | 辐射涡卷 | x⁺=b·y+G(x), y⁺=−x+G(x⁺), G=μx+2(1−μ)x²/(1+x²) |

**要点**:
- 每帧从**随机起点**填充(对 Hopalong/Gumowski-Mira 这类嵌套轨道系统关键,否则只画出一条曲线)
- 自动求边界框(多起点采样)+ 对数密度 tone-map + γ 可调
- 「🎲 随机参数」自动找不发散、不退化的参数;5 种调色板;保存 PNG

**扩展方向**:GPU additive-blend 加速(几千万点实时)、对称混沌(Symmetric Icons)、3D 吸引子投影、参数动画补间。

---

## turbulence.html — 湍流分形（fBm 域扭曲 / 卷曲流）

浏览器直接打开。图形学里真正的"湍流"不是迭代分形,而是 **fBm(分形布朗运动)+ 域扭曲**——和 Popcorn 是两套东西,平滑有机、可实时动画流动。三种模式:

- **域扭曲(Inigo Quilez)**:把坐标用 fBm 反复扭曲 `fbm(p + w·fbm(p + w·fbm(p)))`,用中间向量 q/r 分层着色 → 流体/大理石/水墨
- **湍流脊(ridged)**:`Σ (1−|noise|)` 叠加出尖脊 → 云、烟
- **卷曲流(advection)**:沿隐藏噪声流场迭代推移坐标 → 墨滴扩散、涡旋

参数:层数(octaves)、扭曲强度、缩放、细节增益(gain)、流速(动画)、对比;5 种调色板(水墨/青绿山水/熔岩/深海/霞光);「换形态」随机种子、暂停流动、保存 PNG。

参考:[IQ · domain warping](https://iquilezles.org/articles/warp/) · [IQ · fBm](https://iquilezles.org/articles/fbm/) · [The Book of Shaders ch.13](https://thebookofshaders.com/13/) · [GM Shaders · Turbulence](https://mini.gmshaders.com/p/turbulence)

---

## fluid.html — Stable Fluids（真流体，Navier-Stokes）

浏览器直接打开。**这是真流体**,不是噪声"形似"——参照 [Karl Sims 的 fluid-flow](https://www.karlsims.com/fluid-flow.html),用 Jos Stam 的 Stable Fluids 方法在 GPU 上求解不可压缩 Navier-Stokes。

**每帧的 pass**(WebGL2 多缓冲 ping-pong):
1. 涡量(curl)→ 涡量强化(vorticity confinement,让小涡不被数值耗散抹平)
2. 散度(divergence)
3. 压力泊松方程 Jacobi 迭代(~30 次)
4. 减压力梯度 → 速度场变无散度(不可压缩)
5. 半拉格朗日平流(advect)速度和染料

**玩法**:
- **鼠标按住拖动搅动**——产生真实的涡旋脱落、卷须、混合
- 参数:压力迭代数、涡旋强化、速度/染料耗散、力度、笔刷半径
- 自动喷射(空闲时循环喷彩色墨水)、泼一团、显示染料/速度场、高亮、保存 PNG

**和"湍流"标签的对照**:湍流是 fBm 噪声凑出的"形似"(快、美、静态);流体是真解方程的"真实"(有涡量、质量守恒、鼠标可搅)。把两者并排,正是"形似 vs 真实"的活教材。
