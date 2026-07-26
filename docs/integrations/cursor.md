# Cursor

## 安装与版本要求

使用 Hy3 需要 **Cursor Pro 及以上** 订阅。Cursor 免费版不支持自定义 OpenAI Base URL 与添加自定义模型，因此无法接入 Hy3。

| 订阅版本               | 是否支持 Hy3 | 说明                                                    |
| :--------------------- | :----------: | :------------------------------------------------------ |
| Cursor Free / Hobby    |      ❌      | 不支持自定义 OpenAI Base URL 与自定义模型               |
| Cursor Pro             |      ✅      | 支持 OpenAI 兼容协议与自定义模型，推荐使用              |
| Cursor Business / Enterprise |  ✅      | 同 Pro，并提供团队协作、SSO 等企业级能力                |

## 配置项

打开 Cursor，按 `Ctrl + ,` 进入 **Settings → Models**，完成以下三项配置：

| 配置项                       | 填写值                                | 说明                                                                                                |
| :--------------------------- | :------------------------------------ | :-------------------------------------------------------------------------------------------------- |
| **OpenAI API Key**           | 你的 TokenHub API Key                 | 从腾讯云 TokenHub 控制台获取，填入「OpenAI API Key」输入框，并开启右侧开关                          |
| **Override OpenAI Base URL** | `https://tokenhub.tencentmaas.com/v1` | 手动勾选「Override OpenAI Base URL」开关，将默认 OpenAI 地址替换为 TokenHub 地址                     |
| **Add Custom model**         | `hy3`                                 | 在模型列表底部点击「View All Models → Add custom model」，填入模型 ID `hy3`，添加完成后勾选启用     |

完成 **OpenAI API Key** 与 **Override OpenAI Base URL** 配置后效果如下：

![image-20260723154454851](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260723154454851.png)

在 Models 列表中可以看到已添加并启用的 `hy3` 模型：

![image-20260723154513322](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260723154513322.png)

## 端到端的使用Demo

下面以「生成一个番茄钟计时器 HTML」为例，演示从选择模型到验证运行的完整流程。

### 步骤 1：选择 hy3 模型 + 输入任务提示词

在 Cursor 对话窗口左下角的模型选择器中选择 `hy3`，然后在输入框中键入任务描述，例如：

> 帮我生成一个番茄钟计时器的HTML代码

按回车发送。

![选择 hy3 模型并输入提示词](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260723155431173.png)

### 步骤 2：获得代码

Hy3 会直接在当前工作目录生成文件 `pomodoro-timer.html`（单文件、零依赖），并在对话中说明实现特性。

![Hy3 生成 pomodoro-timer.html](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260723155615771.png)

### 步骤 3：验证运行

用浏览器打开生成的 `pomodoro-timer.html`，可以看到三种模式按预期工作：

- **专注模式**（25 分钟，红色环形进度条）：

  ![专注模式](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260723160052576.png)

- **短休息**（5 分钟，绿色环形进度条）：

  ![短休息](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260723160029447.png)

- **长休息**（15 分钟，蓝色环形进度条）：

  ![长休息](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260723160002410.png)

## 常见注意事项

- **Hy3 在 Cursor 中默认为极速响应模式，暂不支持切换思考模式**。如有思考 / 深度推理需求，请改用其他支持思考模式的模型。