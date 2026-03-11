# 抖音擦边浏览工作流

**日期**: 2026-03-10  
**作者**: OpenClaw Assistant  
**目标**: 自动浏览抖音推荐页，基于可配置的策略检测“擦边”女主播内容，并自动点赞。

---

## 📋 目录

1. [概述](#概述)
2. [架构](#架构)
3. [核心组件](#核心组件)
4. [优化工作流](#优化工作流)
5. [视觉模型：Kimi 与 Ollama](#视觉模型-kimi-与-ollama)
6. [配置](#配置)
7. [使用方式](#使用方式)
8. [性能与优化](#性能与优化)
9. [故障排查](#故障排查)
10. [未来改进](#未来改进)

---

## 概述

**输入**: 抖音推荐页面 (`https://www.douyin.com/?recommend=1`)  
**输出**: 对符合擦边策略的视频点赞（目标数量: 20）  
**约束**: 跳过直播间；避免不必要的截图调用；验证点赞成功。

---

## 架构

```mermaid
graph TD
    A[打开浏览器] --> B[循环]
    B --> C[单次获取元数据]
    C --> D{是直播间?}
    D -->|是| E[跳过]
    D -->|否| F[文本预过滤]
    F -->|非擦边| E
    F -->|可能擦边| G[截图]
    G --> H[视觉分析]
    H --> I{是擦边?}
    I -->|是| J[点赞+验证]
    I -->|否| E
    E --> K[按向下键]
    K --> B
    J --> K
    B --> L{已点赞数 >= 目标}
    L -->|是| M[完成]
    L -->|否| B
```

---

## 核心组件

### 1. `openclaw` 浏览器工具

OpenClaw 提供 `browser` 子命令，通过 CDP (Chrome DevTools Protocol) 控制 Chrome。

**常用命令**:
- `openclaw browser open <url>` — 打开新标签页
- `openclaw browser evaluate --fn "<js>"` — 执行 JavaScript 并返回结果
- `openclaw browser screenshot --json` — 截图，返回文件路径
- `openclaw browser press ArrowDown` — 向下滚动
- `openclaw browser click <ref>` — 根据 ref 点击元素

### 2. `analyze_edge.py`

Python 包装脚本，功能：
- 加载 `edge_policy.md`（偏好规则）
- 调用视觉模型（优先 Kimi，失败时回退到 Ollama）
- 解析输出 JSON，包含字段：`description`, `page_type`, `is_edge`, `reason`

**发送给视觉模型的提示**:
```
分析这张抖音截图，参考以下偏好策略:
[策略文本]

返回 JSON:
{
  "description": "...",
  "page_type": "video"|"live",
  "is_edge": 布尔值,
  "reason": "..."
}
```

### 3. 视觉模型工具

#### Kimi 2.5 (Moonshot) — 主模型

OpenAI 兼容 API，地址 `https://api.moonshot.cn/v1`，模型 `kimi-k2.5`。

脚本: `tools/kimi_query.py`
- 使用 `urllib` 发送 POST 到 `/v1/chat/completions`
- 支持图片 base64 输入
- API key 内嵌（用户提供）

#### Ollama qwen35-uncensored — 备用模型

本地 Ollama 服务，地址 `http://100.108.88.120:11434`。

脚本: `tools/ollama_query.py`
- 纯 urllib 实现，无外部依赖
- Windows 强制 UTF-8 输出

**回退逻辑**（在 `analyze_edge.py` 中）:
```python
data = call(kimi_tool, model="kimi-k2.5")
if data is None or 'is_edge' not in data:
    data = call(ollama_tool, model="qwen35-uncensored")
```

### 4. `douyin_browse_optimized.py`

主循环脚本（由 skill 调用）。优化目标是减少 CDP 往返次数。

**每个视频的处理步骤**:

1. **单次 evaluate** — 一次性获取:
   - `isLive`（扫描文本中是否含“直播中”/“进入直播间”）
   - `author`, `title`, `hashtags`（DOM 解析）
   - `likeButtonRef`, `likeCountRef`, `likeCountText`（通过 dom 结构定位）

2. **直播间判断** — 如果 `isLive` 为 `true`，直接跳过。

3. **文本预过滤** — 如果组合文本中包含非擦边关键词（游戏、体育、新闻等），则跳过，不截图。

4. **截图** — 保存 PNG 到磁盘。

5. **视觉分析** — 运行 `analyze_edge.py` 分析截图。

6. **如果是擦边**:
   - 点击 `likeButtonRef`
   - 再次 evaluate 获取点赞按钮的 element ID
   - 对比 element ID 变化 → 确认点赞成功，计数 +1

7. **滚动** — 按 `ArrowDown`，等待，继续循环。

**终止条件**: 已点赞数达到 `target_count` 或处理视频数达到 `max_videos`。

---

## 详细点赞实现

点赞操作包括 **定位点赞按钮**、**点击** 和 **验证** 三步。

### 步骤 1：定位点赞按钮（通过 `evaluate`）

脚本执行一次 `evaluate`，同时返回元数据（包括点赞按钮信息）。JavaScript 逻辑:

```js
(() => {
  const bodyText = document.body.innerText;
  const isLive = bodyText.includes('直播中') || bodyText.includes('进入直播间');

  // 作者: 第一个 @username 链接
  const authorLinks = Array.from(document.querySelectorAll('a'))
    .filter(a => a.href.includes('/user/') && a.textContent.trim().startsWith('@'));
  const author = authorLinks.length > 0 ? authorLinks[0].textContent.trim() : '';

  // 标题: 查找 cursor=pointer 且长度>5 的链接
  const titleLink = Array.from(document.querySelectorAll('link[cursor=pointer]')).find(l => {
    const txt = l.textContent.trim();
    return txt.length > 5 && !txt.includes('直播中') && !txt.includes('进入直播间');
  });
  const title = titleLink ? titleLink.textContent.trim() : '';

  // 标签: 以 # 开头的链接
  const hashtags = Array.from(document.querySelectorAll('a'))
    .map(a => a.textContent.trim())
    .filter(t => t.startsWith('#'))
    .slice(0, 10);

  // 点赞按钮: 定位第一个 img 后紧跟数字文本的元素组合
  const all = document.querySelectorAll('*');
  let lastImg = null;
  let likeButtonRef = null, likeCountRef = null, likeCountText = null;
  for (let el of all) {
    if (el.tagName === 'IMG') {
      lastImg = el; continue;
    }
    const txt = (el.textContent || '').trim();
    if (lastImg && /\d+\.?\d*\s*万?/.test(txt)) {
      likeButtonRef = lastImg.getAttribute('ref') || null;
      likeCountRef = el.getAttribute('ref') || null;
      likeCountText = txt;
      break;
    }
  }

  return { isLive, author, title, hashtags, likeButtonRef, likeCountRef, likeCountText };
})()
```

**返回值**:
```js
{
  isLive: boolean,
  author: string,
  title: string,
  hashtags: string[],
  likeButtonRef: string|null,
  likeCountRef: string|null,
  likeCountText: string|null
}
```

---

### 步骤 2：点击点赞

使用获得的 `likeButtonRef`:

```bash
openclaw browser click <likeButtonRef>
```

模拟用户点击心形图标。短暂睡眠 1 秒等待 UI 更新。

---

### 步骤 3：验证成功

再次调用相同的 `evaluate` 获取当前点赞按钮的 element ID。如果 element ID 发生变化（点赞前后抖音会替换点赞图标元素，例如从空心❤变为实心❤，对应不同的 element ID），则认为点赞成功，`liked_count += 1`。如果 element ID 未变化，视为失败（可能是已点赞过或点击无效），不重试。

---

## 视觉模型：Kimi 与 Ollama

### Kimi (通过 `kimi_query.py`)

- **提供商**: Moonshot AI
- **端点**: `https://api.moonshot.cn/v1/chat/completions`
- **认证**: Bearer token (`sk-...`)
- **模型**: `kimi-k2.5`（支持图文）
- **优点**: 快速、质量高、符合策略
- **缺点**: 需联网、有速率限制、按 token 计费

### Ollama (通过 `ollama_query.py`)

- **提供商**: 本地 Ollama
- **端点**: `http://localhost:11434/api/chat`
- **认证**: 无
- **模型**: `qwen35-uncensored`（支持视觉）
- **优点**: 免费、离线、无限制
- **缺点**: 需要 GPU，CPU 慢，质量较 Kimi 低

**回退策略**: 优先使用 Kimi；若失败（超时、错误、JSON 解析失败）则自动重试 Ollama。提高可用性。

---

## 配置

### 文件

- `edge_policy.md` — 定义“擦边”含义（暴露衣着、挑逗姿势等）。用于视觉模型提示。
- `openclaw.json` — OpenClaw 主配置。确保 `browser` 工具启用且网关运行。

### 参数（douyin-edge skill）

| 选项 | 默认值 | 说明 |
|------|--------|------|
| `targetCount` | 20 | 需要点赞的擦边视频数量 |
| `maxVideos` | 100 | 达到目标前的最大处理视频数（安全上限） |
| `scrollWaitMs` | 2500 | 按向下键后等待时间（毫秒） |
| `policyFile` | `workspace/edge_policy.md` | 策略 Markdown 文件路径 |
| `visionTool` | `workspace/tools/ollama_query.py` | 备用视觉工具 |
| `kimiTool` | `workspace/tools/kimi_query.py` | 主视觉工具 |

---

## 使用方式

### 1. 确保 OpenClaw 运行

```bash
openclaw status
openclaw gateway start   # 如果未运行
```

### 2. 打开抖音推荐页

```bash
openclaw browser open https://www.douyin.com/?recommend=1
```

### 3. 运行 skill

```bash
openclaw skill douyin-edge browse --target-count 20
```

---

## 未来改进

1. **Playwright 直连** — 绕过 OpenClaw gateway 降低延迟（需自定义客户端）。
2. **增量评估** — 仅查询 DOM 变化部分。
3. **并行视觉** — 排队多个截图并发分析（Kimi 支持批处理？）。
4. **自适应滚动等待** — 检测新视频元素出现（轮询新 ref）而非固定延迟。

---

## 附录：文件结构

```
workspace/
├── edge_policy.md                # 偏好策略
├── douyin_browse_optimized.py   # 主循环（优化版）
├── analyze_edge.py              # 视觉包装器 (Kimi→Ollama)
├── tools/
│   ├── kimi_query.py            # Kimi API 客户端
│   └── ollama_query.py          # Ollama API 客户端
└── skills/
    └── douyin-edge/
        ├── SKILL.md
        └── index.ts

openclaw.json                     # OpenClaw 配置
```
