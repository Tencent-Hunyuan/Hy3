<p align="left">
   <a href="kilo_code_cli.md">English</a>&nbsp;｜&nbsp;中文
</p>

# 在 Kilo Code CLI 中使用 Hy3

Kilo Code 是一个 AI 编程助手，支持 CLI 和编辑器扩展。本文以 Kilo Code CLI 为例，介绍如何通过 Tencent TokenHub 接入并使用 Hy3。

## 1. 安装 Kilo Code CLI

请先安装 Node.js，然后在终端执行以下命令安装 Kilo Code CLI：

```shell
npm install -g @kilocode/cli
```

安装结束后，执行以下命令，若显示版本号则安装成功：

```shell
kilo --version
```

如果命令能够正常输出版本号，说明安装成功。具体安装要求请以 [Kilo Code 官方文档](https://kilocode.ai/docs/cli) 为准。

## 2. 启动 Kilo Code

进入项目目录并执行 kilo：

```shell
cd /path/to/my-project
kilo
```

## 3. 连接 Tencent TokenHub

在 Kilo Code 交互界面中：

1. 输入 `/connect`，打开 **Connect Provider** 面板；
2. 搜索并选择 **Tencent TokenHub**；
3. 填入 Hy3 API Key 并完成连接。

请勿将真实 API Key 写入项目文件、截图或提交到代码仓库。

## 4. 选择 Hy3 模型

在模型列表中选择可用的 Hy3 模型，例如：

- `Hy3`
- `Hy3 preview`

具体可用模型以 Tencent TokenHub 当前页面显示为准。

## 5. 验证连接

连接完成后，可以先发送一条简单消息进行验证：

```text
你好，请用一句话介绍你自己，并说明当前使用的模型。
```

如果能够正常返回结果，说明 Kilo Code CLI 已成功调用 Hy3。

## 6. Demo 展示

完整的端到端 Demo（包括提示词、实际运行结果和项目文件）请参见：

- [Hy3 Agent Configs：Kilo Code CLI Demo](https://github.com/luyb177/hy3-agent-configs/tree/main/kilo-code-cli)

该 Demo 使用 Kilo Code CLI + Hy3 创建一个文本文件统计工具，并完成项目文档、测试和代码审查。

## 7. Kilo Code 编辑器插件

如果希望在 VS Code 等编辑器或 IDE 中使用 Kilo Code 插件，可参考[腾讯云 Kilo Code 插件文档](https://cloud.tencent.com/document/product/1823/131904)。
