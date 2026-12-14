# 离线验证

直接打开仓库根目录的 `index.html` 就能操作。页面只引用本仓库的两份运行时文件，测试数据和演示矢量图由本地页面生成。下列依赖只用于复验。

## 发布与接入

在仓库根目录执行：

```sh
sha256sum -c SHA256SUMS
python qa/build.py
```

单页位于 `proof/Optical-Glass-Playground.html`。v1.0.1 的单页为 97,109 字节，SHA-256 为 `291221d1b020709ef15a164450c0afabf35868ee8cfdead3ac9e16fec0313819`。它把 CSS、JS 嵌入演示页，方便离线复核；接入项目时仍应使用两个独立原文件。构建时还会在同目录输出 `LICENSE`、`NOTICE`；对外分发工作台时保留这两份声明及对应源码。

Windows PowerShell 也可用 `Get-FileHash -Algorithm SHA256 .\optical-glass\*` 对照仓库中的清单。若将两文件复制到应用中的 `vendor/optical-glass/`，可从 `vendor/` 执行 `sha256sum -c /path/to/optical-glass/SHA256SUMS`。校验在压缩或打包之前进行。

## 浏览器测试

使用 Python 3.10+、Playwright、Pillow 和 Chromium。已装对应版本 Chromium 时，设置 `CHROME` 为可执行文件的完整路径；否则可用 `python -m playwright install chromium` 安装对应浏览器。未设置 `TARGET` 时读取根目录 `index.html`。

```sh
python -m pip install playwright pillow
python qa/host.py
python qa/functional.py
python qa/matrix.py
```

- `host.py` 将两份源文件装入独立宿主，不使用演示页的 DOM 或业务逻辑。检查 SVG 和竖向轨道、键盘、拖动、限额、释放及原生 RGB 图像的像素保真度。
- `functional.py` 检查演示页操作、原文件导出、设置、撤销拖动、触控、减少动态效果、无 WebGL 和上下文丢失等路径。若要测构建出的单文件，先将 `TARGET` 设为它的绝对路径。
- `matrix.py` 输出 3 档视口 × 2 种主题色 × 亮暗 × 3 种渲染路径的实拍矩阵。固定 RGB 参考图检查原像素；矢量图的重栅格化差异单独存档。若某格因 GPU 保护转为 CSS，检查 `proof/full/records.json`，再用环境变量 `RECHECK` 指定该格的完整名称重跑。原记录会保留。

测试结果位于 `proof/`，不会进入版本库。无硬件 GPU 时可在隔离的本机演示环境设置 `SOFTWARE=1` 运行 SwiftShader；其负载和退档行为不能代替设备端实测。浏览器模拟触控也不能替代真机 WebView 或 Safari。

额外开销测试需要 Node.js 与 Node 版 Playwright；可通过 `PLAYWRIGHT` 指定模块路径。先生成单页，再运行：

```sh
node qa/performance.cjs proof proof/Optical-Glass-Playground.html mobile
node qa/performance.cjs proof proof/Optical-Glass-Playground.html desktop
```

分别记录滚动与切换期间的主线程耗时、调度间隔、材质绘制以及静止 2 秒后的请求帧数。回调间隔不是显示帧率，JS 耗时也不包含 GPU 执行时间。
