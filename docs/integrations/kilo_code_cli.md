<p align="left">
   <a href="kilo_code_cli_cn.md">中文</a>&nbsp;｜&nbsp;English
</p>

# Using Hy3 with Kilo Code CLI

Kilo Code is an AI coding assistant available as a CLI and editor extension. This guide uses Kilo Code CLI to connect to Hy3 through Tencent TokenHub.

## 1. Install Kilo Code CLI

Install Node.js, then run:

```shell
npm install -g @kilocode/cli
kilo --version
```

See the [Kilo Code documentation](https://kilocode.ai/docs/cli) for current requirements.

## 2. Start Kilo Code

```shell
cd /path/to/my-project
kilo
```

## 3. Connect Tencent TokenHub

In the Kilo Code interface:

1. Enter `/connect` to open **Connect Provider**.
2. Search for and select **Tencent TokenHub**.
3. Enter the Hy3 API key and complete the connection.

Never put a real key in project files, screenshots, or a repository.

## 4. Select the Hy3 Model

Choose an available Hy3 model, such as `Hy3` or `Hy3 preview`. The exact model list depends on the current Tencent TokenHub service.

## 5. Verify the Connection

```text
Hello. Introduce yourself in one sentence and state which model is currently being used.
```

A successful response confirms that Kilo Code CLI can call Hy3.

## 6. Demo

See the [Kilo Code CLI demo](https://github.com/luyb177/hy3-agent-configs/tree/main/kilo-code-cli), which includes prompts, runtime results, and project files. It uses Kilo Code CLI + Hy3 to create a text-file word-count utility and complete documentation, tests, and code review.

## 7. Kilo Code Editor Extension

To use Kilo Code in VS Code or another supported IDE, see the [Tencent Cloud Kilo Code extension guide](https://cloud.tencent.com/document/product/1823/131904).
