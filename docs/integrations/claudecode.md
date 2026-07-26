# Claude Code

## 安装与版本要求

Claude Code 是 Anthropic 推出的命令行 AI 编码工具，需要 Node.js 环境运行。

| 要求          | 说明                                                          |
| :------------ | :------------------------------------------------------------ |
| Node.js       | 需安装 Node.js 18.0 及以上版本                                |
| Claude Code   | 通过 `npm install -g @anthropic-ai/claude-code` 全局安装      |
| 订阅          | 需 Anthropic API 额度或通过 OpenAI 兼容 API 接入 TokenHub     |

## 配置项

通过环境变量配置 Claude Code 接入 Hy3：

| 配置项            | 填写值                                | 说明                                  |
| :---------------- | :------------------------------------ | :------------------------------------ |
| **API Base URL**  | `https://tokenhub.tencentmaas.com/v1` | 设置 TokenHub 服务地址                |
| **API Key**       | 你的 TokenHub API Key                 | 从腾讯云 TokenHub 控制台获取          |
| **Model**         | `hy3`                                 | 通过 `--model hy3` 参数指定模型       |

![image-20260726182121197](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260726182121197.png)![image-20260726182141327](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260726182141327.png)

## 端到端的使用Demo

### 步骤 1：选择 hy3 模型 + 输入任务提示词

在终端中启动 Claude Code，指定模型为 `hy3`，输入任务描述。

![image-20260726182208212](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260726182208212.png)

### 步骤 2：获得代码

Hy3 根据任务描述生成代码。

![image-20260726182221964](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260726182221964.png)

### 步骤 3：验证运行

运行生成的代码，验证结果。

![image-20260726182244792](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260726182244792.png)



## 常见注意事项

- **Hy3 在 Claude Code 中默认为极速响应模式，暂不支持切换思考模式**。如有思考 / 深度推理需求，请改用其他支持思考模式的模型。