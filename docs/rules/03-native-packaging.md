# 03 · 双端封装（EXE / APK）

> 要重打包时读这篇。这是最容易一改就白屏的一段。

## 一、桌面 EXE 链路

```bash
# 1) 前端（必须在 frontend/ 下）
npx tsc --noEmit && npx vite build

# 2) 生成干净 staging
python deploy/package/prepare_app.py

# 3) 编译（CLI 不在 ~/.cargo/bin，在 node_modules 里）
node frontend/node_modules/@tauri-apps/cli/tauri.js build \
  --no-bundle --target x86_64-pc-windows-gnu \
  --config tauri.app.desktop.conf.json
```

产物落到桌面 `Nex-App/`：`Nex.exe` + `WebView2Loader.dll` + `binaries/go-judge.exe`。

### 铁律：`frontendDist` 只能指干净 staging

必须指向 `deploy/package/app`，**绝不能指 `dist/`**。
`dist/` 的 `emptyOutDir:false` 会累积历次产物，被 `include_bytes!` 编进 `.rodata`，
历史上直接产出 120MB 的 APK。

## 二、EXE 自拉后端

同目录放 `nex-backend.json`：

```json
{ "python": "…\\python.exe", "cwd": "…\\server", "args": ["-m","uvicorn","app.main:app","--port","8000"] }
```

EXE 启动后起隐藏窗口 uvicorn。判据看 `nex-boot.log`：

```
spawned → ready → api_probe reachable=true
```

**没有 `[api_probe]` 行 = 前端 JS 一行没执行 = 黑屏，不是网络问题。**
黑屏排除法：同一份 staging 用 `python -m http.server` + Edge 打开，
能正常显示就说明是 WebView2 渲染问题（GPU 合成），不是代码问题。

## 三、APK 链路

```bash
node scratch/build_apk_full.cjs
```

脚本内部顺序：`prepare_app.py` → `tauri android build (aarch64)` → 同步 `libnex.so`
到 `jniLibs/arm64-v8a` → `gradlew assembleRelease` → `zipalign` → `apksigner`。

三个已知坑：

1. `TMP`/`TEMP` **不能删**，要指向干净专用目录（如 `AppData/Local/Temp/nex-apk-tmp`），
   否则 tauri 报 `TEMP isn't set`；同时别污染 Java tmpdir，否则 gradle 失败。
2. `gradlew.bat` 用 `spawnSync` 必须 `shell: true`。
3. `prepare_app.py` 会把 `NEX_MOBILE_DEFAULT_BASES` 覆盖成当前 WLAN IP（DHCP 会变），
   构建脚本必须**显式再注入**公网地址。

包只支持 `arm64-v8a`，x86_64 模拟器装不上，必须真机。

## 四、改名 / 改标题要连带改的地方

改应用名或产物名时，以下**必须同步**，漏一个就出现"桌面还是旧图标/旧名字"：

1. `deploy/package/prepare_app.py` 的 `EXE_OUT` 与自检断言
2. 生成的 `build-app-*.cmd`
3. `CONTRIBUTING.md`
4. 桌面 `Nex-Start.cmd`（里面写死了旧名）
5. 桌面 `.lnk`（COM 建 lnk 被安全策略拦，需 Python 手写 LNK 二进制）

## 五、判题器

- Windows 版把 `go-judge.exe` 用 `include_bytes!` 编进 EXE，运行时释放到
  `%TEMP%/nex-judge-{len}`；外部路径优先，内嵌兜底。
- CSP 必须放行 wasm（Pyodide 要跑）：

```
script-src 'self' 'wasm-unsafe-eval';
connect-src 'self' ipc: http: https: ws: wss: data: blob:;
```

## 六、打包后必验

```bash
python deploy/package/verify_android.py --check   # APK 包内部结构
python deploy/package/verify_icons.py             # 图标逐像素 / so 非 0 字节
```

CI 里跑的是**源级**版本（`verify_icon_sources.py`、
`verify_app_package_sources.py`），因为二进制是 `.gitignore` 的本机产物。
