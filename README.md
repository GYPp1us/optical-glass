# Optical Glass 1.0.1 · 光学材质

一个页面共用一张 WebGL 画布。材质负责光照、折射和镜片位移，宿主保留原生文字、图标、焦点、业务状态与事件。只需两份静态文件，合计 **48,689 字节**，运行时无需构建、网络服务或第三方库。

- **预览**：直接打开 [index.html](index.html)，或按[复验说明](docs/verification.md)生成单文件工作台。
- **接入**：复制 [optical-glass/](optical-glass/) 中的 CSS 和 JS，使用同一版本；修改宿主样式时另写覆盖层，保持原文件可校验。
- **更新**：在应用中记录来源仓库、标签及完整提交号。用 [SHA256SUMS](SHA256SUMS) 复核两份文件，避免只有一端、一个文件或 PWA 缓存更新。

```sh
git clone --branch v1.0.1 https://github.com/GYPp1us/optical-glass.git
cd optical-glass
git rev-parse HEAD
sha256sum -c SHA256SUMS
git archive --format=zip --output=../optical-glass-1.0.1.zip HEAD optical-glass SHA256SUMS LICENSE NOTICE
```

源自独立光学实验版本 `9a32b4a30c2ad2bf2f23d633cf994d57ce2a4da6`，运行时与演示源码按原字节引入。

## 许可与来源

自 **v1.0.1** 起，本项目采用 [GNU 通用公共许可证第 2 版](LICENSE)（`GPL-2.0-only`，仅第 2 版）。[NOTICE](NOTICE) 记录来源、适用文件与许可声明。标签 v1.0.0 保留原状；两版的运行时和演示源码逐字节相同。

接入时使用 v1.0.1 或其对应提交。随应用分发时一并保留许可证全文、版权及来源声明，并遵守 GPLv2 对修改标识、对应源代码及结合作品分发的要求。运行时的 JS、CSS 即可编辑源文件，不依赖第三方构建产物。

## 两分钟走完一条真实路径

1. 右上打开「外观」，切换「实体 / 玻璃」、亮暗和六个预设，或点十六进制颜色入口自选。调整入射角和光强，比较编辑卡上缘与背光侧。材料设置和文本草稿只留本机；禁用存储时本次会话仍可操作。
2. 编辑作品名和展签，按 Tab 走过两种排版。导出 → 选 SVG 或文字 → 确认，下载的是当前作品或展签的原始文件。用 Esc 可逐层回退。
3. 在「清单」滚动 50 张卡，同时切纸张、尺寸和色调；底栏可横拖，松手提交，拖出或按 Esc 取消。「状态」可在三个拉伸档间切换。菜单靠近真实触发器。
4. 「画廊」点击作品打开原图。图片与深色操作条是兄弟元素，不截取媒体纹理。「材质」查看当前路径、缓冲尺寸和可见面预算。

## 最小接入

```html
<link rel="stylesheet" href="./optical-glass/material.css">
<body data-surface="canvas" data-mode="light" data-material="glass"
      style="--mat-accent:#8053bf">
  <section data-surface="glass-card" style="padding:24px">
    <label>标题 <input data-surface="inset"></label>
    <button data-surface="ceramic" data-primary>保存</button>
  </section>
  <nav data-glass-group data-surface="glass-lens" aria-label="浏览视图">
    <button type="button" aria-pressed="true">画廊</button>
    <button type="button" aria-pressed="false">清单</button>
  </nav>
  <script src="./optical-glass/optical-glass.js"></script>
  <script>
    const group = document.querySelector('nav');
    group.addEventListener('click', event => {
      const item = event.target.closest('button');
      if (!item) return;
      for (const el of group.children) el.setAttribute('aria-pressed', String(el===item));
      // 宿主在这里切换真实视图。
    });
    const material = OpticalGlass.mount(document.body);
  </script>
</body>
```

## 从主题到材质

- 根节点声明 `data-surface="canvas"`。推荐未变换的页面根容器，覆盖整个视口；一页挂一次。材质是一个 `pointer-events:none`、固定且位于 DOM 之后的光学底层，文字、SVG、输入法、业务动作由宿主原样保留。不要用不透明祖先盖住底层。独立工作面建议避免相互覆盖，给底栏预留不参与滚动的区域；矩形滚动容器按溢出边裁剪。旋转、透视、非对称四角、复杂 clip-path 不属于本版几何协议。
- 主题入口：`--mat-accent:#8053bf`（推荐不透明 #RGB 或 #RRGGBB）、`--mat-mode:light | dark` 或 `data-mode`、`--mat-material:glass | solid` 或优先的 `data-material`。根令牌变化自动更新；若主题在更外层或外部样式表中变化，执行一次 `refresh()`。衍生 `--mat-ink`、`--mat-muted`、`--mat-active`、`--mat-on` 与 `--mat-focus`。亮暗各有独立基底，并限制把过浅或过暗自选色直接当文字前景。
- 半径：`--mat-radius` 工作面、`--mat-control` 陶瓷、`--mat-sheet` 顶层、`--mat-track` 轨道、`--mat-inset` 内缩；`--mat-inner=max(0px, outer - inset)`。入口用 CSS px。紧凑轨 12/3/9，普通 18/3/15，常驻轨 35/5/30；在轨道上设置变量，而非逐按钮修补。玻璃和 CSS 只换视觉，不替换布局节点。
- 选择器：`data-glass-group`、`data-glass-group="vertical"` 或 `data-surface="glass-lens"`。项目可用原生 button、链接、role=button/tab/radio/option 或可聚焦的单个 `data-glass-item` 自定义控件。每轨保证一项有 `aria-current="page"` / `aria-pressed` / `aria-selected` / `aria-checked="true"`，或 `data-selected`。不要把多选塞进单镜片。内容可含任意原生 DOM、SVG 与文字；脚本不解析路径、不复制按钮。方向键改变焦点，Enter/空格按宿主原生语义提交；自定义 role 的键盘激活仍由宿主负责。拖动超过 7 CSS px 且主轴占优才捕获，垂向滚动优先；只在有效松手时触发一次按钮 click，不提前改路由。弹性 `data-elastic="firm|soft|fluid"`，速度形变与静压缩放另计。
- 浮层：`<dialog data-surface="glass-sheet">` 用原生 `.showModal()` / `.close()`，标题绑定 `aria-labelledby`。工作台演示底部抽屉、居中确认、锚定操作菜单。最高活动层独占画布，底层退回实体，退出后按当前状态重建。样式变化开启的自定义面板请同步切换 hidden/open/aria-hidden，并自行提供焦点陷阱和关闭后的回焦。应用需要超出旧浏览器 dialog 能力时使用既有弹层系统及其无障碍补丁。
- 画框：在 `data-surface="frame"` 放 img/video，深色 `data-frame-tools` 置于媒体后、常规排版流中。保留四角而不对原图圆切；圆角关系作用于外壳和工具条。状态用 `aria-busy`、`role="switch"` + `aria-checked`、`data-state="success|warning|danger"` 及可选 `data-signal`。等待带只在增强态播放，业务仍负责防重入。
- 加载顺序：建议基础 reset → material.css → 业务布局。组件使用低优先级 :where，避免在后层对所有 button 重置 background、border 或对所有媒体施加滤镜。PWA 预缓存两文件并与页面同版本更新；严格 CSP 项目用外置脚本和样式，不直接部署含内联脚本的单页演示。无需网络接口、授权密钥、摄像头或图像读取权限。

## JS 契约

```js
const fx = OpticalGlass.mount(root, {
  material: 'glass',                // 可省略，按当前 DOM/CSS 决定
  light: { angle:27, intensity:1, radius:.43, parallax:.028 },
  maxPixels: 1600000, maxVisible: 16,
  onStatus: ({engine,reason,quality,preference,lossCount}) => {},
  onFrame: ({ms,painted,measured,groups,width,height,skips,moving}) => {},
  onError: message => {}
});
fx.setMaterial('solid');   // 改偏好；不是强制突破系统显示偏好
fx.setLight({angle:-30, intensity:.85});
fx.refresh();              // 外层主题、布局或宿主动画完成后
fx.destroy();              // 卸载时释放观察器、监听器、GL 程序和缓冲
```

同一个根重复挂载返回同一实例。光线角度 −180…180°，强度 0…1.35，扩散半径 0.14…0.95，视差 0…0.055。回调可不传；回调不要在每帧改变控件尺寸。状态看 `data-mat-engine="webgl2|webgl1|css"`，不要将临时回退写回用户偏好。页面只有诊断用的 window.playground，材质包只暴露 OpticalGlass.mount 和上述四个实例方法。

## 设置 → 外观 → 材质

```js
const key = 'appearance:material:v1';
let preference = 'glass';
try { if (localStorage.getItem(key)==='solid') preference = 'solid'; } catch {}
const optics = OpticalGlass.mount(document.body, {material: preference});
function setAppearance(next) {
  if (next !== 'glass' && next !== 'solid') return;
  preference = next;
  optics.setMaterial(next);
  try { localStorage.setItem(key, next); } catch { /* 显示“本次会话生效” */ }
  // 更新两个原生选项的 aria-pressed；实际效果另读 data-mat-engine。
}
```

若宿主已有同步设置存储，复用其枚举字段即可，不存背景，不依赖 URL。下列是面向 Image Studio 的可选适配示意：

```css
body[data-surface="canvas"] {
  --mat-accent: var(--accent);
  --mat-radius: var(--radius-card, 16px);
  --mat-control: var(--radius-control, 12px);
  --mat-sheet: var(--radius-sheet, 24px);
  --mat-track: var(--choice-radius, 12px);
  --mat-inset: var(--choice-inset, 3px);
}
```

工作区另读 `--radius-workspace`，在宿主主题变化时同步明暗并 `refresh()`。历史语义映射见 [IS-36+4.csv](docs/IS-36+4.csv)，其中的观察次数不是新版覆盖率。旧壁纸采样、路径重绘等没有进入运行时；旧折射率与轮廓、非透明度的折射、镜片弹簧、轨道上下光弧同轴、主次分工与顶层独占以新方式保留。

## 光学范围、显存与失效策略

这是解析投影光场的实时近似，不是背景截图，也不是三维多次散射积分。共同的方向光束与漫射项在视口坐标中求值。圆角 SDF 倒角生成法线，斜率 2.15(1−u)^1.4；Snell 的 n=1.47、Schlick 菲涅尔和局部光线足迹导数增强焦散。R/B 采样间距上限 1.16 CSS px。主题色以 4.5% 混入照明，按下只改变几何、聚光与厚度，不通过透明度伪造折射。轨道回光与上弧同轴，横向光斑 σ=clamp(0.107×轨长,15,52) px。卡、轨、镜片、浮层边宽依次限制为 8、5、7.5、15 CSS px，且不超过短边的 27.5%。

- WebGL2 优先，在不可用时试 WebGL1；初始化/着色器失败立即使用 CSS。无 GL、主动实体、减少运动、减少透明、增强对比和强制颜色均保留 DOM。系统偏好变化在线重读。静止后停止请求帧，页面隐藏即取消，恢复后重扫。没有 2D 逐像素读回、业务纹理、离屏 FBO、深度、模板、多采样或常驻动画主循环。
- 移动类（含 coarse 指针或 Android/iOS/Mobile 标识）上限 160 万像素；桌面 320 万。输出缩放取 `min(DPR, 2, sqrt(预算/面积), 单轴上限/宽, 单轴上限/高)` 再乘档位，单轴还受 4096、MAX_VIEWPORT_DIMS 和 MAX_RENDERBUFFER_SIZE 约束。可用 maxPixels 主动下调。RGBA8 单色面移动约 6.10 MiB，桌面 12.21 MiB；若作三份色面估算约 18.31 / 36.62 MiB。此预算只约束本库的绘制缓冲，系统合成、backdrop-filter、驱动缓存与其他页面资源另计。Android WebView 和 iOS Safari 没有统一、可由网页保证的物理显存总量。
- 正常 / 节能 / 最低三档缩放 1 / .58 / .34，可见光学面 16 / 10 / 6；自定义 maxVisible 最多 24，后两档仍限制 10 / 6。每次最多测量本档上限 +4 个候选，IntersectionObserver 配合矩形裁剪，优先浮层和镜片。超量工作面保留 CSS。连续压力时，主线程绘制成本 >10 ms 或调度滞后 >46 ms 记 1，滞后 >95 ms 记 2，正常减 .55；三档债务达到 8/12/24 依次下调或转 CSS。
- WebGL2 使用单帧在途栅栏、零超时轮询。阻塞 >95 ms 临时恢复 CSS 外壳；>225 ms（或 >95 ms 且已有 3 点负载）直降最低档；1.5 s 仍未返回则 CSS。不可把被跳过的回调当成 GPU 出图。普通持续高负载降级可通过主动实体 → 玻璃重试；卡死或重复丢失需重新挂载。
- 首次 webglcontextlost 阻止默认处理并切 CSS；浏览器发出 webglcontextrestored 后重建程序、缓冲和当前布局，从节能档或更低档恢复。30 秒内二次丢失则本实例保持 CSS；浏览器没有恢复通知时保留 CSS。离开页面请主动 destroy。

查阅：[MDN · 按像素估算预算](https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices)、[上下文丢失](https://developer.mozilla.org/en-US/docs/Web/API/HTMLCanvasElement/webglcontextlost_event)、[恢复](https://developer.mozilla.org/en-US/docs/Web/API/HTMLCanvasElement/webglcontextrestored_event)。上述像素和压力阈值是本包策略，不是浏览器规范值。文字核验参照 [WCAG 2.2 · 1.4.3](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)；抽样前景/实绘背景检查不能替代对接入后整站的可访问性审计。
