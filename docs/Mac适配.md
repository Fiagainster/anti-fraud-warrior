# macOS 适配说明

## 结论

**内容层可以适配，但当前 Windows 交付包不能直接在 Mac 上运行。**

游戏本体是 UZDoom 引擎 + PK3/WAD 内容，地图、ZScript、菜单、图鉴、成就都是跨平台的；
不能直接双击的只有 Windows 的 `uzdoom.exe` 和 `反诈战士启动器.exe`。

Mac 需要一个 **macOS 版 UZDoom 5.0.3**，再配本包的 `run-mac.command`。

## 现在能用的方式（内容包 + 自备引擎）

1. 在 Mac 上安装 UZDoom 5.0.3（官方 macOS 构建，或自行用源码构建）。
   - Apple Silicon / Intel 要选对应架构；
   - 如果自行构建，建议 Universal 构建：`-DCMAKE_OSX_ARCHITECTURES="arm64;x86_64"`。
2. 把 Windows 包里的内容解压到 Mac 的某个目录，例如 `~/Games/fanzha`。
3. 确保存在：
   - `fanzha-demo.pk3`
   - `freedoom1.wad`
   - `maps/FZ01.wad` … `FZ04.wad`
   - `uzdoom.cfg`
4. 把 `run-mac.command` 放到同一目录，执行：

   ```bash
   chmod +x run-mac.command
   ./run-mac.command
   ```

   如果 UZDoom 不在 `/Applications/UZDoom.app`：

   ```bash
   UZDOOM_APP="$HOME/Applications/UZDoom.app" ./run-mac.command
   # 或
   UZDOOM_BIN="/path/to/uzdoom" ./run-mac.command
   ```

5. 第一次运行会生成 `fz-settings.cfg`；删除它可以恢复默认设置。

## Mac 上的启动器/快捷方式

- 现在提供的是 `run-mac.command`，可以双击；
- 想要“正式 App”体验，需要用 macOS 的 **Automator / Platypus** 把 `run-mac.command` 包成 `.app`；
- 对外分发还要做 Apple Developer ID 签名和公证，否则 Gatekeeper 会拦“未验证的开发者”。

## 还需要在 Mac 上验证的

- UZDoom 5.0.3 的 macOS 构建与 Freedoom 的兼容性；
- 字体渲染、中文输入、Vulkan/OpenGL 后端；
- 手柄、全屏、窗口缩放；
- `fz-settings.cfg` 的保存路径和权限。

这些必须在真机 Mac 上跑，Windows 上只能做内容/脚本层面的准备。
