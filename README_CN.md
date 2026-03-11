<div align="center">

<img src="assets/logo.png" width="280" />

# PhdBooster 🎓🚀

**提升摸鱼质量 = 提升科研效率**

*你负责改变世界，我负责帮你找到好看的视频* ✨

[![OpenClaw](https://img.shields.io/badge/Powered%20by-OpenClaw-red?style=flat-square)](https://github.com/anthropics/openclaw)
[![HuggingFace](https://img.shields.io/badge/🤗%20Model-Qwen3.5--9B--Uncensored-yellow?style=flat-square)](https://huggingface.co/LEONW24/Qwen3.5-9B-Uncensored)
[![Platform](https://img.shields.io/badge/Platform-抖音%20%7C%20小红书-pink?style=flat-square)]()
[![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)]()

[English](./README.md) | **[中文](./README_CN.md)**

</div>

---

## 🤔 这是什么？

读博压力大，刷视频放松却总刷到卖货和新闻？

**PhdBooster** 是一个基于 [OpenClaw](https://github.com/anthropics/openclaw) 的 AI 自动浏览助手——它在你写论文的时候默默帮你刷抖音/小红书，用视觉大模型**真正"看懂"**每一条视频，遇到符合你审美的内容自动点赞收藏，帮你把推荐算法训练成你喜欢的样子。

```
你在写论文 📝
  → PhdBooster 在帮你刷视频 📱
    → AI "看懂"每条内容 👁️
      → 符合口味？自动点赞收藏 ❤️
        → 平台算法学会你的偏好 🧠
          → 你放下论文打开手机，满屏都是你爱看的 😏
```

<div align="center">
<img src="assets/banner.png" width="400" />

*The more you use, the more you save — 用得越多，省得越多（指摸鱼时间）*
</div>

---

## 💡 为什么需要 PhdBooster？

- 🔥 组会被老板喷完，需要看点好看的缓解一下
- 💥 实验跑崩了，需要看点好看的平复心情
- 📄 Paper 被拒了，需要看点好看的重建信心
- 🌙 Deadline 前通宵，需要看点好看的续命

但打开手机全是卖货、新闻、知识付费……好不容易放松五分钟，全浪费了 😑

**PhdBooster 的哲学：摸鱼十分钟顶别人半小时，省下来的时间多看两篇 paper，这不就 boost 了吗** 🤷

---

## 🏗️ 架构

```mermaid
graph TD
    A[🌐 打开浏览器] --> B[🔄 主循环]
    B --> C[📊 单次 Evaluate 获取元数据]
    C --> D{🎙️ 是直播间?}
    D -->|是| E[⏭️ 跳过]
    D -->|否| F[📝 文本预过滤]
    F -->|非目标内容| E
    F -->|可能感兴趣| G[📸 截图]
    G --> H[🧠 视觉模型分析]
    H --> I{❤️ 符合偏好?}
    I -->|是| J[👍 点赞 + 验证]
    I -->|否| E
    E --> K[⬇️ 下滑到下一条]
    K --> B
    J --> K
    B --> L{🎯 达到目标数?}
    L -->|是| M[✅ 完成]
    L -->|否| B
```

**两级过滤漏斗**，既准又省：

1. **文本快筛** 🏷️ — 解析标题、标签、作者信息，包含游戏/体育/新闻等关键词直接跳过，节省约 60% 的截图开销
2. **视觉精筛** 👁️ — 对潜在目标截图，交给视觉大模型按你的偏好策略分析，真正"看懂"画面内容

---

## 📱 实际运行效果

<div align="center">

<img src="assets/demo-analysis.jpg" width="300" />
&nbsp;&nbsp;&nbsp;&nbsp;
<img src="assets/demo-screenshot.jpg" width="300" />

*左：AI 分析视频后判断"非目标→跳过" | 右：AI 对不同视频的截图分析与对比*

</div>

可以看到 AI 会详细描述视频内容，然后基于你的偏好策略给出判断理由——不是盲目点赞，而是真的**有脑子**在看 🧠

---

## 🛠️ 技术栈

### 浏览器自动化

基于 **OpenClaw Browser**（底层为 Chrome CDP），真实浏览器操作，行为和人类一模一样。通过单次 `evaluate` 调用一次性获取页面元数据（作者、标题、标签、点赞按钮定位），最小化 CDP 往返次数。

### 主力 LLM

使用 **OpenRouter** 上的 `step-3.5-flash:free` 作为主力推理模型 🚀 吐 token 飞快，趁免费还没下架赶紧用起来！

由于该模型不支持多模态输入，视觉分析通过**工具调用**委托给专门的视觉模型 👇

### 视觉模型（双保险）

**主力 — Kimi 2.5 (Moonshot AI)**
- 端点：`https://api.moonshot.cn/v1/chat/completions`
- 模型：`kimi-k2.5`
- 优点：速度快、质量高、理解策略准确

**备用 — 本地 Ollama**
- 模型：基于 [**LEONW24/Qwen3.5-9B-Uncensored**](https://huggingface.co/LEONW24/Qwen3.5-9B-Uncensored) 🤗
- 优点：完全免费、离线可用、无内容审查限制（你懂的 😏）
- 已上传至 HuggingFace，开箱即用

**回退逻辑**：优先 Kimi → 失败/超时/解析异常 → 自动切换 Ollama，保证可用性。

### 偏好策略

你的"审美标准"就是一个 **Markdown 文件**（`edge_policy.md`），改完即生效，零代码调参。支持配置多份偏好策略随时切换 🔄

---

## 🚀 快速上手

### 前置条件

- [OpenClaw](https://github.com/anthropics/openclaw) 已安装并运行
- Python 3.10+
- （可选）本地 Ollama 服务 + [LEONW24/Qwen3.5-9B-Uncensored](https://huggingface.co/LEONW24/Qwen3.5-9B-Uncensored) 模型

### 1. 启动 OpenClaw

```bash
openclaw status
openclaw gateway start   # 如果未运行
```

### 2. 打开目标平台

```bash
# 抖音
openclaw browser open https://www.douyin.com/?recommend=1

# 小红书
openclaw browser open https://www.xiaohongshu.com/explore
```

### 3. 配置偏好策略

告诉 OpenClaw 生成什么样的偏好策略 `*_policy.md`，告诉 AI 你喜欢什么、不喜欢什么：

```markdown
# 偏好策略

**目标内容（满足任一即点赞）：**
- 你喜欢的类型A
- 你喜欢的类型B
- ...

**非目标内容（跳过）：**
- 游戏、体育、新闻
- ...

**阈值：宽松**
```

### 4. 开始运行

```bash
openclaw skill douyin-edge browse --target-count 20
```

然后回去写论文吧 ☕ 回来的时候 20 个赞已经点完了。

---

## 📁 项目结构

```
PhdBooster/
├── 📂 assets/
│   ├── logo.png                   # 项目 Logo（龙虾博士）
│   ├── banner.png                 # 品牌横幅
│   ├── cabian_definition.png      # 擦边内容定义参考图
│   ├── demo-analysis.jpg          # 运行截图：AI 分析判断
│   └── demo-screenshot.jpg        # 运行截图：视觉对比
├── 📄 edge_policy.md              # 偏好策略（中文）
├── 📄 edge_policy_en.md           # Preference policy (English)
├── 📄 douoyin_edge_workflow.md    # 详细工作流（中文）
├── 📄 douyin_edge_workflow_en.md  # Workflow documentation (English)
├── 🐍 analyze_edge.py             # 视觉分析包装器（Kimi → Ollama 回退）
├── 🔧 kimi_query.py               # Kimi 2.5 API 客户端
├── 🔧 ollama_query.py             # Ollama API 客户端
├── 📋 SKILL.md                    # OpenClaw Skill 定义
├── 📋 TOOLS.md                    # 工具参考文档
├── 📋 README.md                   # 英文版 README
└── 📋 README_CN.md                # 本文件（中文版）
```

---

## 📚 文档导航

- [**SKILL.md**](./SKILL.md) — OpenClaw Skill 定义：命令、配置项、工作原理
- [**TOOLS.md**](./TOOLS.md) — 工具参考：Ollama 本地模型的文本与视觉查询用法
- [**douoyin_edge_workflow.md**](./douoyin_edge_workflow.md) — 抖音浏览详细工作流（中文） | [English](./douyin_edge_workflow_en.md)
- [**edge_policy.md**](./edge_policy.md) — 偏好策略（中文） | [English](./edge_policy_en.md)

---

## ⚠️ 已知不足 & Roadmap

**当前痛点：**

- 🐢 OpenClaw 吞吐较慢，即使用 step-3.5-flash 速度也一般
- ⏱️ OpenClaw Browser 的 CDP 操作延迟是原生的 ~10 倍（snapshot / screenshot / evaluate 平均 10s）

**未来计划：**

- 🔌 Playwright 直连绕过 OpenClaw Gateway，大幅降低延迟
- ⚡ 并行视觉分析——排队多截图并发送模型
- 🧠 自适应滚动等待——检测新内容加载而非固定延迟
- 📊 策略自学习——收集误报/漏报反馈自动优化偏好策略
- 🌐 更多平台支持（B站、微博……）

---

## 🤗 开源模型

视觉分析的备用模型已上传至 HuggingFace：

👉 [**LEONW24/Qwen3.5-9B-Uncensored**](https://huggingface.co/LEONW24/Qwen3.5-9B-Uncensored)

基于 Qwen3.5-9B 的 uncensored 版本，去除了内容安全限制，适合本项目的视觉判断场景。配合 Ollama 部署，完全本地运行，免费无限制。

---

## 📜 Disclaimer

本项目仅供学习和研究用途。使用自动化工具操作第三方平台可能违反其服务条款，请自行评估风险，佛系使用，后果自负。

---

<div align="center">

**PhdBooster 🎓🚀**

*让每一次摸鱼都物超所值*

Made with ❤️ by a stressed PhD student

</div>
