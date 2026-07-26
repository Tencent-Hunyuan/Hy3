# Cline

## 安装与版本要求

Cline 是一款开源、免费的 VSCode 扩展，无任何订阅要求。

| 要求       | 说明                                      |
| :--------- | :---------------------------------------- |
| VSCode     | 需安装 VSCode 1.84.0 及以上版本           |
| Cline 扩展 | 在 VSCode 扩展市场搜索「Cline」免费安装   |
| 订阅       | 无需付费，开源免费                        |

在 VSCode 扩展市场搜索并安装 Cline：

![安装 Cline](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260723163641819.png)

## 配置项

打开 Cline 侧边栏，点击设置（齿轮）图标进入 API 配置页面，完成以下配置：

| 配置项           | 填写值                                | 说明                                           |
| :--------------- | :------------------------------------ | :--------------------------------------------- |
| **API Provider** | `OpenAI Compatible`                   | 必须选择 OpenAI 兼容模式，而非默认的 Anthropic |
| **Base URL**     | `https://tokenhub.tencentmaas.com/v1` | 填写在 API 地址栏，指向腾讯云 TokenHub 服务    |
| **API Key**      | 你的 TokenHub API Key                 | 从腾讯云 TokenHub 控制台获取                   |
| **Model ID**     | `hy3`                                 | 在模型名称栏输入，Cline 通过该 ID 调用 Hy3     |

API Provider 选择 OpenAI Compatible：

![API Provider 选择](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260723164154051.png)

填写完整配置：

![填写配置](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260723164325112.png)

## 端到端的使用Demo

### 步骤 1：选择 hy3 模型 + 输入任务提示词

在 Cline 对话窗口中确认模型已配置为 `hy3`，然后在输入框中键入任务描述并发送。

![第一次对话](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260723164604165.png)

### 步骤 2：获得代码 + 验证运行

Cline 以 Agent 模式自主完成任务：读取 / 创建文件、编辑代码、运行命令，最终交付可运行的结果。

![跑通任务](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260723170049519.png)

## 常见注意事项

- **Hy3 在 Cline 中默认为极速响应模式，暂不支持切换思考模式**。如有思考 / 深度推理需求，请改用其他支持思考模式的模型。
- Cline 以 Agent 模式运行，会自动执行文件读写和终端命令，请在信任的项目目录中使用。