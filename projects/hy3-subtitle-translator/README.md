# Hy3 Subtitle Translator

## 独立应用仓库

https://github.com/dungan1/hy3-subtitle-translator

## 项目简介

Hy3 Subtitle Translator 是一个由 Hy3 API 驱动的多语言 SRT 字幕翻译 CLI 应用。

应用能够在保留字幕编号、时间轴和顺序的情况下完成字幕翻译，并支持上下文提示、翻译风格、自定义指令和语气重写。生成的字幕可以进一步导入视频，形成目标语言字幕视频。

## 核心能力

- 支持英文、日文、中文等多语言字幕翻译
- 保留 SRT 字幕编号、时间戳和顺序
- 支持上下文、术语表和翻译风格
- 支持自定义语气重写指令
- 支持批量翻译、缓存、断点恢复和失败重试
- 提供 CLI、自动化测试、示例字幕和演示视频
- 使用 OpenAI 兼容格式调用 Hy3 API

## Hy3 在系统中的作用

Hy3 负责源语言识别、术语分析、上下文理解、批量字幕翻译和语气重写。

SRT 解析、编号与时间轴保持、缓存、检查点、响应校验和文件输出由本地 Python 程序完成。

## 快速开始

完整安装和使用方法请查看独立应用仓库：

https://github.com/dungan1/hy3-subtitle-translator#readme

## 演示材料

- 演示步骤：https://github.com/dungan1/hy3-subtitle-translator/blob/main/examples/demo/demo.md
- 演示视频：https://github.com/dungan1/hy3-subtitle-translator/blob/main/examples/demo/demo.mp4
- 英文测试字幕：https://github.com/dungan1/hy3-subtitle-translator/blob/main/examples/demo_en.srt
- 中文参考字幕：https://github.com/dungan1/hy3-subtitle-translator/blob/main/examples/demo_zh.srt

## 测试

项目提供不需要 API Key 的自动化测试：

```powershell
python -m pytest -q
