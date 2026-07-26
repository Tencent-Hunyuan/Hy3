<p align="left">
   <a href="trae_cn.md">中文</a>&nbsp;｜&nbsp;English
</p>

# Using Hy3 with Trae

This guide explains how to connect Trae to Hy3 through the OpenAI Chat Completions-compatible interface. UI labels and configuration fields may change between Trae releases; consult the [Trae documentation](https://www.trae.ai/docs) and [community guide](https://forum.trae.cn/t/topic/11480) for the latest information.

## 1. Install Trae

Download and install the version for your operating system from the [official Trae download page](https://www.trae.ai/download).

## 2. Add a Custom Model

Trae provides two ways to open the model configuration page.

### From Settings

Open **Settings → Models → Add model**.

![Model configuration entry in Trae settings](assets/01_tare_first.png)

### From a Conversation

Select **Add model** in the model list in a conversation.

![Model configuration entry in the conversation model list](assets/02_trae_second.png)

## 3. Configure Hy3

On the **Add custom model** page, select **Custom configuration** and enter:

| Field | Guangzhou | Singapore |
| --- | --- | --- |
| API format | OpenAI Chat Completions | OpenAI Chat Completions |
| Request URL | `https://tokenhub.tencentmaas.com/v1` | `https://tokenhub-intl.tencentmaas.com/v1` |
| Model ID | `hy3` | `hy3` |
| API key | Guangzhou Hy3 API key | Singapore Hy3 API key |

The API key and request URL must belong to the same region. Otherwise authentication may fail or the request may be unreachable.

![Trae custom Hy3 model configuration](assets/03_trae_third.png)

Create a key in the [Tencent Cloud TokenHub API key console](https://console.cloud.tencent.com/tokenhub/apikey). Never expose a real key in a repository, screenshot, or public log.

## 4. Verify the Connection

Save the configuration, select the `hy3` model, and send:

```text
Hello. Introduce yourself in one sentence and state which model is currently being used.
```

A successful response confirms that Trae is calling Hy3 through TokenHub. You can then try code analysis, feature implementation, or test-generation tasks in a real project.

## 5. Demo

See the [Trae demo](https://github.com/luyb177/hy3-agent-configs/tree/main/trae), which includes screenshots, prompts, source files, and tests. It uses Trae + Hy3 to create a text-file word-count utility and verify the result.

## 6. Troubleshooting

### Incorrect endpoint

Use the OpenAI Chat Completions format and make sure the request URL ends with `/v1`. Do not mix Guangzhou and Singapore endpoints.

### Invalid API key

Check that the key is complete and active, and that it matches the selected endpoint region.

## 7. References

- [Trae official download page](https://www.trae.ai/download)
- [Trae documentation](https://www.trae.ai/docs)
- [Trae community integration guide](https://forum.trae.cn/t/topic/11480)
- [Tencent Cloud TokenHub API key console](https://console.cloud.tencent.com/tokenhub/apikey)
