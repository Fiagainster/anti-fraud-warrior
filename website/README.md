# 反诈战士 · 净网行动 — 宣传站

纯静态、零构建、零第三方运行时请求。所有样式、脚本、字体与截图都在本目录内，可直接部署到 GitHub Pages。

- 线上地址：<https://fiagainster.github.io/anti-fraud-warrior/>
- 发布方式：`.github/workflows/pages.yml` 在 `main` 分支的 `website/` 变更后自动上传并部署
- 本地预览：在仓库根目录运行 `python -m http.server 4173 --directory website`，打开 <http://127.0.0.1:4173/>

## 页面结构

| 区块 | 文件 / 功能 |
|---|---|
| 顶部行动栏、首屏 | `index.html` → `.hero`；截图 `assets/screenshots/hero.webp`（v1.8.0 第一章实机） |
| 话术拦截带 | 纯 CSS 无限滚动；悬停暂停；`prefers-reduced-motion` 下改为可横向滚动 |
| 案卷介绍 | `#brief`，浅色「卷宗纸」；资金链、四句话与关键数字 |
| 四章战役 | `#chapters`，四张 `chapter-*.webp` 实机截图 |
| 核心玩法 | `#how`，可点击的「数据终端」试答（JS 随机排序，答对 / 答错 / 重试状态） |
| 军械库 | `#arsenal`，四件反诈道具的 `role=tablist` 切换（支持方向键） |
| 角色图鉴 | `#cast`，11 个角色的像素立绘与详情切换 |
| 实机画廊 | `#gallery`，六张截图 + 原生 `dialog` 大图查看（← / → / Esc）；主题曲试听使用本地 OGG |
| 下载区 | `#download`，v1.8.0 直链、三步启动、完整 SHA-256 一键复制 |
| FAQ / 页脚 | 原生 `details` 折叠；96110 与 110 为 `tel:` 链接 |

## 素材来源与更新

- 截图：2026-12-22 用 v1.8.0 最终包实拍，客户端区域裁切后转为 WebP（见 `assets/screenshots/`）。
  - 首屏、军械库四张：`tools/fz_ctl.py weaponshow` 的 v1.8.0 实机结果。
  - 第二章、第三章、第四章场景：同版本实机采集；README 与站内均注明「实机画面」。
- 角色立绘：直接取自 `game/sprites/` 的待机帧（透明底、最近邻放大 3 倍），未改画。
- 字体：`ZCOOL QingKe HuangYou` 与 `Fusion Pixel 12px`（均为 SIL OFL 1.1），仅保留本页用到的字，许可文本在 `assets/fonts/`。
- 主题曲：`game/music/title.ogg` → `assets/audio/net-pursuit.ogg`（《净网追缉》，104 BPM，约 83 秒）。

## 修改约定

1. 文案 / 结构与交互分离：页面在 `index.html`，样式在 `styles.css`，行为在 `app.js`。
2. 任何新的中文字符加入页面后，请重新生成 `assets/fonts/*.woff2` 子集，避免新字回退到系统字体。
3. 不引入外部 CDN、追踪脚本或自动播放声音；所有动效尊重 `prefers-reduced-motion`。
4. 下载链接与校验值对应 v1.8.0 最终重发版：
   - `https://github.com/Fiagainster/anti-fraud-warrior/releases/download/v1.8.0/fanzha-demo-v1.8.0.zip`
   - 大小 100,495,633 bytes
   - SHA-256 `AB07A054C8744669A4064382DBC6F392FF3715658B6D2F5405490E83F8F6A07A`
