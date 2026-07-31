# Hy3 模型速览（示例知识库文档）

Hy3 是腾讯混元团队开发的 Mixture-of-Experts（MoE）大模型：

- 总参数量：295B，激活参数 21B，MTP 层参数 3.8B
- 层数：80（不含 MTP 层），MTP 层 1 层
- 注意力：64 头 GQA，8 个 KV head，head dim 128
- 上下文长度：256K
- 词表大小：120832
- 专家数：192 个专家，top-8 激活
- 精度：BF16（另提供 FP8 量化版 Hy3-FP8）

## 推理部署

推荐使用 vLLM 或 SGLang 部署，8 卡 H20-3e 或更大显存 GPU。
OpenAI 兼容 API，推荐采样参数 temperature=0.9、top_p=1.0。
通过 chat_template_kwargs.reasoning_effort 控制推理深度：
no_think（直接回答）、low、high（深度思考）。

## 许可证

Apache License 2.0。
