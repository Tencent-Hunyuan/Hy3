# WorkBuddy

## 安装与版本要求

WorkBuddy 是腾讯推出的全场景 AI 智能体桌面工作台，需下载桌面客户端并登录账号。

| 要求             | 说明                                       |
| :--------------- | :----------------------------------------- |
| WorkBuddy 客户端 | 从官网下载并安装 WorkBuddy 桌面端          |
| 账号             | 已注册并登录 WorkBuddy 账号                |
| 网络             | 需要网络连接以调用 AI 模型服务             |

![打开 WorkBuddy](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260724143053410.png)

## 配置项

在 WorkBuddy 设置页面中进入模型配置，完成以下配置以接入 Hy3：

| 配置项       | 填写值                                | 说明                                |
| :----------- | :------------------------------------ | :---------------------------------- |
| **API 类型** | OpenAI 兼容                           | 选择 OpenAI 兼容模式接入            |
| **Base URL** | `https://tokenhub.tencentmaas.com/v1` | 填写腾讯云 TokenHub 服务地址        |
| **API Key**  | 你的 TokenHub API Key                 | 从腾讯云 TokenHub 控制台获取        |
| **模型 ID**  | `hy3`                                 | 填入模型名称                        |

配置过程：

![配置步骤 1](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260724143137191.png)

![配置步骤 2](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260724143529933.png)

![配置步骤 3](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260724143644336.png)

![配置步骤 4](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260724143836645.png)

## 端到端的使用 Demo

下面以"开发一个支持 Markdown 渲染的个人博客网站"为例，展示在 WorkBuddy 中从提出需求到获得可运行代码的完整流程。

### 步骤 1：输入任务需求

在 WorkBuddy 对话中输入需求，并指定由 hy3 模型处理。例如：

> 帮我开发一个个人博客网站，博客主题是【博客主题】。要求：包含文章列表、文章详情、标签分类、关于页面，支持 Markdown 渲染。

![输入任务需求](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260726194704536.png)

Hy3 收到任务后快速完成代码生成，并提示可通过 `http://localhost:8137/` 预览。

### 步骤 2：查看生成的代码

在生成的项目中，`app.js` 负责 Markdown 渲染、文章排序与页面路由。下图为 `app.js` 的核心片段：

![生成的代码](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260726194103993.png)

### 步骤 3：验证运行

直接打开浏览器访问本地预览地址，即可看到博客首页：包含导航栏（首页 / 标签 / 关于）、最新文章列表、标签分类等完整效果。

![博客运行效果](C:\Users\rose\AppData\Roaming\Typora\typora-user-images\image-20260726194729519.png)

## 常见注意事项

- **Hy3 在 WorkBuddy 中默认为极速响应模式，暂不支持切换思考模式**。如有思考 / 深度推理需求，请改用其他支持思考模式的模型。