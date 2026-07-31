# Non-streaming vs streaming

比较客户端观测到的总耗时，以及流式请求的首 token 时延：

```bash
python -m pip install --upgrade openai
python examples/compare_streaming.py
```

两次请求使用同一组参数：

```json
{"model":"hy3","messages":[{"role":"user","content":"用两句话解释什么是 API。"}],"temperature":0.9,"top_p":1.0,"max_tokens":128,"stream":false}
```

第二次请求额外设置 `stream: true`。非流式响应从 `choices[0].message.content` 解析；流式响应从每个 `choices[0].delta.content` 解析并拼接。计时从调用开始到响应结束，首 token 计时取第一个非空 delta 的时间。

示例输出（仅用于说明格式）：

```text
non-streaming total: 1.842s
streaming first token: 0.241s
streaming total: 1.801s
```

网络、并发和服务端批处理会影响结果，应在自己的负载下比较。
