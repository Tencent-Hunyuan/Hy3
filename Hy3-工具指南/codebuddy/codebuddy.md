# CodeBuddy 接入 Hy3 指南



## 安装与版本要求



- **CodeBuddy 版本**：桌面客户端最新版（从 [官网](https://www.codebuddy.cn) 下载安装）

- **操作系统**：Windows 10+ / macOS 12+

- **TokenHub API Key**：需提前在 TokenHub 控制台创建



## 配置步骤



### 1. 获取 TokenHub API Key



1. 访问 [TokenHub API Key 管理页面](https://console.cloud.tencent.com/tokenhub/apikey)

2. 点击“创建 API Key”

3. 在“可访问范围”中，如果选择“限定范围”，必须勾选 **Hy3**

4. 创建成功后，立即复制并保存 API Key



### 2. 在 CodeBuddy 中添加自定义模型



1. 打开 CodeBuddy，进入“打开agents”

2. 选择“添加模型”，提供者选择“自定义 / Custom”

3. 填写以下配置信息：



| 配置项 | 填写内容 |

|--------|----------|

| 接口地址 | `https://tokenhub.tencentmaas.com/v1/chat/completions` |

| API Key | 填入第 1 步获取的 TokenHub API Key |

| 模型名称 | `hy3-preview` |

| 输入上下文 | 256K |

| 输出上下文 | 32K |



4. 点击保存



### 3. 验证配置



1. 重启 CodeBuddy

2. 在模型列表中选择 **`hy3-preview`**

3. 输入测试消息：`你好，请介绍一下你自己`



## 端到端使用 Demo



### 场景背景



在日常工作中，药企商务人员每月需将多个 Excel 销售报表合并为一张总表，并按药品名称汇总生成统计报告。传统手工操作耗时约 4 小时，且易出错。本 Demo 展示如何在 CodeBuddy 中使用 Hy3 模型生成自动化脚本，解决该重复性工作痛点。



### 操作流程



#### 1. 切换模型



在 CodeBuddy 对话框输入 `/model`，从模型列表中选择 `hy3-preview`。



#### 2. 输入任务需求



向 Hy3 发送以下提示词：



> 我是一个药企工作人员，每个月需要把多个 Excel 销售报表合并成一张总表，并生成按药品汇总的统计报告，请帮我生成一个 Python 脚本。



> ![任务输入截图](screenshots/codebuddy_renwu.png)



#### 3. Hy3 生成交付物



Hy3 响应需求，生成交付文件清单。



> ![对话输出截图](screenshots/codebuddy_duihua.png)



**产物 1：README.md**



使用说明文档，包含功能说明、安装依赖、配置及运行步骤。



> ![README.md 截图](screenshots/codebuddy_readme.png)



**产物 2：tasks**



任务拆解列表，将脚本开发划分为 4 个可执行子任务。



> ![tasks 截图](screenshots/codebuddy_tasks.png)



### Demo 结论



Hy3 在 CodeBuddy 中完成了从需求理解到代码生成的全过程，生成的脚本可直接用于药企报表合并场景，验证了 Hy3 的代码生成与任务拆解能力。



## 常见注意事项



| 问题 | 解决方案 |

|------|----------|

| 401 Unauthorized | API Key 无效或已删除，在 TokenHub 重新生成 |

| 404 Not Found | 检查接口地址是否以 `/chat/completions` 结尾 |

| 模型列表找不到 hy3-preview | 保存配置后，完全退出并重新打开 CodeBuddy |

| API Key 创建时未勾选 Hy3 | 重新创建 Key，确保勾选 Hy3 |



## 总结



CodeBuddy 接入 Hy3 的完整流程：



1. 在 TokenHub 创建 API Key，确保勾选 Hy3

2. 在 CodeBuddy 中添加自定义模型，填入正确的接口地址和 API Key

3. 重启后选择 hy3-preview 模型，验证对话

4. 通过真实任务验证 Hy3 的实际能力

