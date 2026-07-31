# Hy3 在主流 AI 产品中的使用指南

## Part A：在主流 AI 产品中使用 Hy3

本文以 **Hy3 + 腾讯云 TokenHub** 为例，记录从安装、配置到完成真实任务的完整流程。当前已覆盖下列 6 个工具，满足 Part A 的“≥ 5 个”要求：

| 工具 | 类型 | 端到端任务 | 结果素材 |
| --- | --- | --- | --- |
| [Cursor](#1-cursor) | AI IDE | 说明 Agent 使用流程 | 配置截图；Free Plan 可能无法完成自定义模型任务 |
| [CodeBuddy](#2-codebuddy) | AI IDE / AI 工具 | 分析当前项目目录和文件内容 | `imgs/image-21.png` |
| [WorkBuddy](#3-workbuddy) | AI 工具 | 在 Working/Coding 模式中发起工作任务 | `imgs/image-10.png`、`imgs/image-24.png` |
| [Cline](#4-cline) | VS Code 插件 | 分析当前仓库 | `imgs/image-4.png`、`imgs/image-5.png` |
| [Dify](#5-dify) | 低代码 / Agent 平台 | 搭建小红书标题生成 Chatflow | `imgs/image-18.png`、`imgs/image-19.png` |
| [Claude Code CLI](#6-claude-code-cli) | AI 工具 / 命令行 | 通过 CLI 对话确认 Hy3 模型调用 | `imgs/image-26.png`、`imgs/image-27.png`、`imgs/image-29.png` |

> 版本说明：除特别注明外，以下步骤均建议使用各工具官网提供的当前稳定版。不同版本的菜单名称和界面布局可能略有差异，但配置字段含义相同。

### 提交目录结构

```text
ShowCase/
├── README.md              # Part A 工具指南索引 + Part B 作品说明
├── imgs/                  # README 使用的截图
└── demo/                  # 可独立运行的小作品
    ├── README.md          # 小作品说明
    ├── index.html
    ├── style.css
    ├── game.js
    └── demo录屏.mkv       # 不超过 1 分钟的 Demo 视频
```

将 `README.md` 和 `imgs/` 一并放入 Hy3 仓库的 `docs/integrations/` 后，README 中的相对路径仍然有效；`demo/` 可作为独立开源小作品提交。

## 0. 开始前：准备 Hy3 连接信息

### 通用配置

| 配置项 | 推荐值 |
| --- | --- |
| Base URL | `https://tokenhub.tencentmaas.com/v1` |
| Model / Model ID | `hy3` |
| API Key | 在[腾讯云 TokenHub 控制台](https://console.cloud.tencent.com/tokenhub/apikey?regionId=1)创建 |
| 协议 | Cursor、CodeBuddy、WorkBuddy、Cline 使用 **OpenAI Compatible**；Dify 使用腾讯 TokenHub 模型供应商插件；Claude Code CLI 使用 **Anthropic Compatible** |

注意：Base URL 填到 `/v1` 即可，不要再拼接 `/chat/completions`；模型名填写 `hy3`，不要填写展示名称或中文名称。API Key 只应保存在本地配置中，不要提交到 Git 仓库、截图或公开文档。

---

## 1. Cursor

### 安装与版本要求

1. 打开 [Cursor 官网](https://cursor.com/agents)，下载对应操作系统的桌面版。
2. 安装后登录 Cursor 账号，并打开一个本地项目文件夹。
3. 建议使用当前稳定版；若要手动选择自定义模型或使用 BYOK，请确认当前账号套餐支持 Custom Model/BYOK。

### 配置

进入 `Settings → Models`，打开 **Override OpenAI Base URL**，填写：

```text
OpenAI API Key: <你的 TokenHub API Key>
Override OpenAI Base URL: https://tokenhub.tencentmaas.com/v1
Model: hy3（如果当前套餐支持 Custom Model，则在 Models 中新增并选择 hy3）
Protocol: OpenAI Compatible
```

![Cursor 设置中的 OpenAI API Key 和 Base URL](imgs/image.png)

### 对话与真实任务说明

当前使用的是 Cursor Free Plan。该计划可能不支持 Custom Model、手动选择模型或 BYOK，因此虽然可以完成 Base URL 和 API Key 的配置，但不一定能够实际选择 `hy3` 并跑通任务。本文保留完整操作流程供支持自定义模型的套餐参考；当前没有将 Cursor 伪装成已跑通的真实结果。

在 Agent/Chat 中先发送一条最小测试消息：

```text
请用一句话介绍你自己，并说明当前使用的模型名称。
```

如果当前账号支持自定义模型，可打开一个实际项目，执行下面的仓库分析任务：

```text
请分析当前仓库：
1. 说明项目的目录结构和主要入口；
2. 找出最重要的配置文件；
3. 指出一个可以立即改进的问题，并给出修改建议。
请先阅读文件，不要直接修改代码。
```

当前素材仅包含 Cursor 的配置截图；由于 Free Plan 可能无法使用自定义模型，因此没有真实任务结果截图。

### 常见注意事项

- Free 计划可能限制 Custom Model、手动选模型和 BYOK；如果 `hy3` 无法保存或模型选择器被锁定，先检查套餐权限。
- Base URL 和 API Key 分别填入对应字段，不要把完整的 `/chat/completions` 地址填入 Base URL。
- 如果能打开对话但 Agent 工具调用失败，检查当前模型是否允许工具调用，并在项目级别确认文件访问权限。

---

## 2. CodeBuddy

### 安装与版本要求

1. 进入 [CodeBuddy 官网](https://www.codebuddy.cn/home/)下载桌面版。
2. 安装后登录，创建或打开一个本地项目文件夹。
3. 建议使用官网提供的当前稳定版；首次使用时允许 CodeBuddy 访问当前项目目录。

![CodeBuddy 下载页面](imgs/image-6.png)
![CodeBuddy 打开项目](imgs/image-7.png)

### 配置

CodeBuddy 内置模型列表中如果已经出现 **Hy3**，可以直接选择。使用自定义模型时，在模型设置中选择 `Custom`，填写：

```text
Provider: Custom
Base URL: https://tokenhub.tencentmaas.com/v1
API Key: <你的 TokenHub API Key>
Model Name: hy3
Protocol: OpenAI Compatible
Tool Calling: 开启
Reasoning: 按需开启
```

![CodeBuddy 选择 Hy3 或配置自定义模型](imgs/image-8.png)
![CodeBuddy 自定义模型配置](imgs/image-23.png)

### 第一次对话与真实任务

先发送：

```text
你好。请确认当前模型可以读取项目文件，并告诉我当前项目根目录名称。
```

然后执行真实任务：

```text
请分析当前项目文件夹：
1. 列出根目录下的文件；
2. 读取其中的 Markdown 文件并概括内容；
3. 输出项目结构和下一步建议。
```

![CodeBuddy 第一次对话](imgs/image-22.png)
![CodeBuddy 完成项目分析任务](imgs/image-21.png)

### 常见注意事项

- 如果内置 Hy3 可以直接使用，优先使用内置配置；自定义模型仅在需要手动填写网关地址时使用。
- 自定义配置中的模型名称必须是 `hy3`，不要把 `hy3:hy3` 等 UI 展示字符串复制到 Model Name 字段。
- 需要执行读写文件或命令时，确认已开启工具调用，并在执行前检查 CodeBuddy 的权限确认弹窗。
- API Key 只保存在本地设置中，分享截图前应遮挡密钥。

---

## 3. WorkBuddy

### 安装与版本要求

1. 进入 [WorkBuddy 官网](https://www.codebuddy.cn/work/)，选择对应操作系统版本安装。
2. 登录账号，创建新任务或打开已有工作空间。
3. 建议使用官网当前稳定版；截图中的 WorkBuddy 版本为 `v4.10.4`，新版本的菜单位置可能变化。

![WorkBuddy 安装与工作模式界面](imgs/image-9.png)

### 配置

WorkBuddy 可以直接在模型列表中选择 Hy3；也可以在模型设置中添加自定义模型：

```text
Provider: Custom / 自定义
Base URL: https://tokenhub.tencentmaas.com/v1
API Key: <你的 TokenHub API Key>
Model Name: hy3
Protocol: OpenAI Compatible
Tool Calling: 开启
Reasoning: 开启（如当前版本提供该选项）
```

保存后，在输入框底部的模型选择器中切换到 `Hy3`。

![WorkBuddy 直接选择 Hy3](imgs/image-24.png)
![WorkBuddy 添加自定义 Hy3 模型](imgs/image-25.png)

### 第一次对话与真实任务

选择 `Coding` 或 `Working` 模式，先发送：

```text
请确认你正在使用 Hy3，并简要说明当前工作空间中有哪些文件。
```

然后执行一个可验证的工作任务，例如：

```text
请读取当前工作空间中的项目说明文件，提炼：
1. 项目目标；
2. 当前已有功能；
3. 最值得优先处理的一个问题。
请先给出分析，不要直接删除或覆盖文件。
```

![WorkBuddy 在 Working 模式中选择 Hy3](imgs/image-10.png)

### 常见注意事项

- `Coding` 更适合代码和仓库任务，`Working`/日常办公模式更适合文档、资料整理等任务。
- 自定义模型对话正常但工具不执行时，检查“工具调用”开关和当前模式是否支持本地工作区操作。
- 输入、输出上下文长度建议先使用供应商默认值；手动设置过大可能导致请求失败或响应变慢。
- “内置模型”和“自定义模型”是两条配置路径，切换模型后要确认输入框底部显示的是 `Hy3`。

---

## 4. Cline

### 安装与版本要求

1. 安装当前稳定版 [Visual Studio Code](https://code.visualstudio.com/)。
2. 打开扩展市场，搜索 `Cline` 并安装官方扩展。
3. 打开一个本地仓库，在 VS Code 侧边栏进入 Cline。

![VS Code 中安装 Cline](imgs/image-1.png)

### 配置

首次打开 Cline 时选择 **Bring my own API key**，在 Provider 页面填写：

```text
API Provider: OpenAI Compatible
Base URL: https://tokenhub.tencentmaas.com/v1
OpenAI Compatible API Key: <你的 TokenHub API Key>
Model ID: hy3
Protocol: OpenAI Compatible
```

![Cline 选择自带 API Key](imgs/image-2.png)
![Cline OpenAI Compatible 配置](imgs/image-3.png)

模型配置中的上下文窗口、输出长度优先使用供应商默认值；如果 Cline 提供 `Use different models for Plan and Act`，首次测试时先关闭，确保两个阶段都使用 `hy3`。

### 第一次对话与真实任务

先发送：

```text
请读取当前工作区的目录结构，用 3 条要点概括这个仓库的用途。
```

确认回复正常后执行真实任务：

```text
请分析当前仓库：
1. 找到项目入口文件；
2. 说明主要模块之间的关系；
3. 检查 README 与实际目录是否一致；
4. 给出一个低风险的改进建议。
只读分析，不要修改文件。
```

![Cline 第一次对话成功](imgs/image-4.png)
![Cline 完成“分析当前仓库”任务](imgs/image-5.png)

### 常见注意事项

- Provider 要选择 `OpenAI Compatible`，不要选择仅适用于 OpenAI 官方接口的选项。
- Cline 的 Plan/Act、工具调用和命令执行涉及文件权限；首次执行建议逐条确认，并避免直接运行来源不明的命令。
- 如果出现上下文过长或模型响应异常，先降低上下文窗口/输出长度，再检查 Base URL 是否多拼接了路径。
- Cline 会把 API Key 保存在本地扩展设置中，发布截图前请确认密钥已被隐藏。

---

## 5. Dify

### 安装与版本要求

本文使用 Dify Cloud，不需要本地安装：

1. 打开 [Dify Cloud](https://cloud.dify.ai/signin?redirect_url=%2F)并注册/登录。
2. 如果使用自部署 Dify，建议使用当前稳定版，并确认实例能够访问 TokenHub 网关。
3. 进入工作区后打开模型供应商设置。

![Dify 登录页面](imgs/image-11.png)

### 配置

在 `集成 → 模型供应商` 中找到并安装 **腾讯 TokenHub**；随后点击“添加模型”，填写：

```text
Model Name: hy3
API Key: <你的 TokenHub API Key>
Protocol: 使用腾讯 TokenHub 供应商插件提供的协议适配
Base URL: 由供应商插件处理；若使用通用 OpenAI 兼容配置，则填写
           https://tokenhub.tencentmaas.com/v1
```

![Dify 安装腾讯 TokenHub 模型供应商](imgs/image-12.png)
![Dify 添加 Hy3 模型](imgs/image-13.png)
![Dify 保存模型配置](imgs/image-14.png)

### 第一次对话与真实任务

1. 进入“工作室”，选择“创建空白应用”。
2. 选择 `Chatflow`/工作流并创建。
3. 在 LLM 节点中选择 `hy3`，填写以下 System Prompt：

```text
你是一名专业的小红书运营专家。

你的任务：根据用户提供的产品信息，生成高点击率的小红书标题。

要求：
1. 标题控制在 20 字以内；
2. 使用年轻化表达；
3. 可以适当加入 emoji；
4. 输出 10 个不同风格的标题；
5. 不要解释，只输出标题。
```

4. 点击预览，在聊天框输入：

```text
产品：机械键盘
目标用户：程序员
风格：科技感
```

5. 检查是否返回 10 个标题；测试通过后点击“发布”。

![Dify 创建空白应用](imgs/image-15.png)
![Dify 创建 Chatflow](imgs/image-16.png)
![Dify 配置 Hy3 的 LLM 节点](imgs/image-17.png)
![Dify 预览 Chatflow](imgs/image-18.png)
![Dify 完成标题生成并发布](imgs/image-19.png)

### 常见注意事项

- 模型供应商插件、模型名称和 API Key 三者都配置成功后，LLM 节点的模型列表中才会出现 `hy3`。
- Chatflow 中要确认 LLM 节点确实选择了 `hy3`，不要只在供应商设置页保存后就直接预览。
- 公开发布应用前，检查 API Key 是否仅保存在服务端配置中，并设置合理的访问权限和调用额度。
- 如果自部署 Dify 无法请求 TokenHub，检查服务器网络、HTTPS 证书和出站访问策略。

---

## 6. Claude Code CLI

### 安装与版本要求

1. 按照 [Claude Code 官方文档](https://docs.anthropic.com/en/docs/claude-code/overview)安装 Claude Code CLI。
2. 安装并启动 `cc switch`，用于切换 Claude Code 的供应商配置。
3. 建议使用 Claude Code 和 `cc switch` 的当前稳定版；本次结果截图中的 Claude Code 版本为 `v2.1.177`。

### 配置

在 `cc switch` 中选择 Claude Code，配置供应商并填写 TokenHub API Key。Claude Code 使用 Anthropic 风格的环境变量，与前面几个 OpenAI Compatible 客户端不同：

![cc switch 选择 Claude Code 供应商](imgs/image-26.png)

```json
{
  "env": {
    "ANTHROPIC_BASE_URL": "https://tokenhub.tencentmaas.com/v1",
    "ANTHROPIC_AUTH_TOKEN": "your-api-key",
    "ANTHROPIC_MODEL": "hy3",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL": "hy3",
    "ANTHROPIC_DEFAULT_SONNET_MODEL": "hy3",
    "ANTHROPIC_DEFAULT_OPUS_MODEL": "hy3"
  }
}
```

![Claude Code 配置环境变量](imgs/image-27.png)

### 第一次对话与真实任务

在项目目录中启动 Claude Code：

```bash
claude
```

先发送模型确认消息：

```text
你是什么模型？
```

随后继续验证当前调用的模型：

```text
你是 hy3 吗？请说明当前请求实际使用的模型。
```

Claude Code 返回模型说明，并确认当前请求由 `hy3` 驱动，说明 CLI 已完成从配置、启动到模型调用的端到端验证。

![Claude Code CLI 使用 Hy3 完成对话验证](imgs/image-29.png)

### 常见注意事项

- Claude Code CLI 使用 Anthropic 风格的环境变量，不能直接照搬 Cursor、Cline 等工具的 OpenAI Compatible 配置字段。
- `ANTHROPIC_MODEL` 以及三个默认模型变量都填写 `hy3`，避免不同阶段切换到未配置的模型。
- 如果出现模型不存在或无权访问的提示，检查 TokenHub 是否开通了 Anthropic 协议适配、模型权限和 Base URL 是否匹配。
- API Key 不要写入项目文件或提交到 Git；分享终端截图前确认密钥没有显示。


## Part B：用 Hy3 做一个小作品

### 作品：网页端“跳一跳”小游戏

这是一个使用 **CodeBuddy + Hy3** 完成的轻量网页小游戏。通过一次 Agent 任务，让 Hy3 读取目标目录、生成多个前端文件，并在本地预览和调试最终效果。

| 项目 | 内容 |
| --- | --- |
| 作品形式 | 网页小游戏 |
| 使用工具 | CodeBuddy |
| 调用模型 | Hy3 |
| Hy3 核心能力 | Agent 式多文件生成、工具调用、代码理解与调试 |
| 技术栈 | HTML + CSS + JavaScript Canvas |
| 项目目录 | [`ShowCase/demo`](demo/) |
| 独立作品 README | [`demo/README.md`](demo/README.md) |

### 需求与实现

在 CodeBuddy 中输入以下指令：

```text
请在 .\Hy3\ShowCase\demo 目录制作一个网页端的“跳一跳”小游戏。

要求：
1. 使用 HTML、CSS 和原生 JavaScript 实现，不依赖外部框架；
2. 支持鼠标、触摸和空格键操作；
3. 按住蓄力，松开后根据蓄力时间跳跃；
4. 跳到方块中心获得额外分数；
5. 显示当前分数和最高分，并支持重新开始；
6. 适配桌面和移动端屏幕；
7. 完成后启动本地预览并检查是否存在明显报错。
```

Hy3 在 Agent 流程中完成了以下工作：

1. 读取 `ShowCase` 和 `ShowCase/demo` 目录，确认目标目录结构。
2. 创建 `index.html`、`style.css` 和 `game.js` 三个文件。
3. 编写 Canvas 游戏循环、蓄力跳跃、落点检测、计分和游戏结束逻辑。
4. 使用 `localStorage` 保存最高分，并处理鼠标、触摸和键盘输入。
5. 启动本地预览，检查游戏画面和交互效果。

![CodeBuddy 使用 Hy3 生成并预览“跳一跳”小游戏](imgs/image-30.png)

### 运行方式

直接打开 [`ShowCase/demo/index.html`](demo/index.html) 即可运行。若浏览器限制本地文件访问，也可以在项目根目录启动静态服务器：

```bash
python -m http.server 8080 --directory ShowCase/demo
```

然后访问 <http://localhost:8080>。

操作方式：

- 点击或触摸并按住：蓄力；
- 松开鼠标或触摸：起跳；
- 键盘按住空格：蓄力，松开空格：起跳；
- 跳到下一个方块后增加分数，落空后显示本局得分和最高分。

### Demo 视频

录制了不超过 1 分钟的完整演示，展示从小游戏启动、蓄力跳跃、计分到游戏结束/重新开始的流程：

[播放“跳一跳”小游戏 Demo 视频](demo/demo录屏.mkv)

项目源代码：

- [`index.html`](demo/index.html)：页面结构和游戏 UI；
- [`style.css`](demo/style.css)：响应式布局、按钮和视觉样式；
- [`game.js`](demo/game.js)：游戏状态、物理运动、碰撞检测、计分和输入处理。

### 完成情况

该作品满足 Part B 要求：它是一个可独立运行的小型网页 Demo，实际调用了 Hy3 的 Agent、工具调用和代码生成能力，并提供了完整源代码、运行截图和不超过 1 分钟的演示视频。
