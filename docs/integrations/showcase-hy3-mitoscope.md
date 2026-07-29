# 小作品：Hy3 MitoScope

项目地址：<https://github.com/blues-kun/hy3-mitoscope>

69 秒双流程视频：
<https://github.com/blues-kun/hy3-mitoscope/blob/main/docs/assets/hy3-mitoscope-demo.mp4>

Hy3 MitoScope 是一个轻量、可审计的科研分析 Web 应用，选择显微图像分析和多文档科研
问答两个具体场景展示 Hy3 的 Agent、工具调用、长文生成和推理能力。

## Hy3 承担什么

Hy3 是项目中唯一的外部生成模型，负责：

- 把研究问题拆成计划和工具调用；
- 为多文档问题生成受约束的子目标 DAG；
- 判断每个子目标的 passage 证据是否充分；
- 生成逐条引用的科研回答和显微分析报告；
- 对最终文本执行引用与过度推断审查。

本地图像代码负责 TIFF 读取、Otsu 分割、连通域、骨架、形态指标和预计算寿命图统计；
检索器负责排序、跨语言文档多样性召回、DAG 边界检查和引用白名单。显微工具参数由本地
TIFF 元数据绑定；最终数值还要经过精确值允许列表，未知引用与模型派生数值会被拦截。

## Demo A：显微 TIFF 到引用报告

```text
上传合成 TIFF
-> Hy3 规划
-> Hy3 调用 analyze_microscopy
-> 本地分割和指标计算
-> 检索公开方法学证据
-> Hy3 引用报告
-> Hy3 Reviewer
```

公开样本是确定性生成的双通道合成数据：通道 0 为线粒体强度，通道 1 为预计算寿命图。
项目不声称从原始 TCSPC/PTU 光子拟合 FLIM。

![Hy3 MitoScope desktop Guest demo](./assets/mitoscope-desktop-guest.png)

> 上图是本地 Guest 演示模式的真实截图，用于展示界面和确定性图像结果；它不是在线 Hy3
> API 成功证据。

## Demo B：论文到可核验证据链

```text
上传两篇以上 PDF/TXT
-> Hy3 生成最多三个子目标
-> 本地校验 DAG、环和最多两层依赖
-> 自适应一跳/两跳检索
-> Hy3 逐目标核验证据
-> 最多一轮补充检索
-> passage 级引用回答
-> Reviewer 拒绝未知引用
```

简单事实问题保持单跳；跨论文比较或机制桥接问题才进入第二跳。父节点结果只能作为下一跳查询
条件，不能直接充当事实。最终答案只允许引用实际检索到的 `[D1:C0]` 片段。

![Hy3 MitoScope mobile Guest demo](./assets/mitoscope-mobile-guest.png)

## 本地运行

```bash
git clone https://github.com/blues-kun/hy3-mitoscope
cd hy3-mitoscope
cp .env.example .env
# 设置 HY3_API_KEY、HY3_BASE_URL，HY3_MODEL 保持 hy3
./run.sh
```

打开 `http://127.0.0.1:8765`。也可以执行：

```bash
docker compose up --build
```

## 可复现与安全边界

- Apache-2.0 开源，提供 `.env.example`、一键启动和 Docker；
- Guest 会话通过随机 HttpOnly Cookie 隔离，上传内容不进入仓库；
- 合成 TIFF 和公开文献元数据不包含患者、实验室或未发表数据；
- 当前自动化测试为 `27 passed`，另有 Hy3-only 源码扫描；
- 2026-07-29 已通过真实 Hy3 API 完成两条流程，并提交脱敏报告与 69 秒视频；
- CodeBuddy/WorkBuddy 实际贡献仍在项目发布清单中，完成前不会写成已验收。

演示脚本见项目仓库
[`docs/DEMO_SCRIPT.md`](https://github.com/blues-kun/hy3-mitoscope/blob/main/docs/DEMO_SCRIPT.md)。
真实 API 的问题发现与修复记录见
[`docs/LIVE_VALIDATION_ZH.md`](https://github.com/blues-kun/hy3-mitoscope/blob/main/docs/LIVE_VALIDATION_ZH.md)。
