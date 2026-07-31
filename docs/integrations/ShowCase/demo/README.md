# 跳一跳：Hy3 小作品

这是一个使用 **CodeBuddy + Hy3** 生成的原生网页小游戏。作品使用 Hy3 的 Agent 能力读取目标目录、生成多文件前端代码，并通过本地预览完成交互验证。

## 功能

- 按住鼠标、触摸屏或空格键蓄力，松开后起跳；
- 根据落点距离计算分数，跳到方块中心可获得额外分数；
- 显示当前分数和最高分；
- 使用 `localStorage` 保存最高分；
- 支持游戏结束后重新开始；
- 使用 Canvas 绘制，适配桌面和移动端屏幕。

## 运行

直接打开 `index.html`，或从项目根目录启动本地静态服务器：

```bash
python -m http.server 8080 --directory ShowCase/demo
```

然后访问 <http://localhost:8080>。

## 文件结构

```text
demo/
├── index.html       # 页面结构和游戏 UI
├── style.css        # 布局和视觉样式
├── game.js          # 游戏循环、输入、碰撞和计分逻辑
├── demo录屏.mkv     # 不超过 1 分钟的演示视频
└── README.md        # 本说明
```

## Hy3 生成记录

在 CodeBuddy 中选择 Hy3，输入：

```text
请在 .\Hy3\ShowCase\demo 目录制作一个网页端的“跳一跳”小游戏。
要求使用 HTML、CSS 和原生 JavaScript，支持鼠标、触摸和空格键，按住蓄力后松开起跳，显示当前分数和最高分，并完成本地预览验证。
```

Hy3 随后完成了目录读取、`index.html` / `style.css` / `game.js` 的创建以及本地预览验证。

## Demo

- 效果截图：[CodeBuddy 生成并预览小游戏](../imgs/image-30.png)
- 演示视频：[demo录屏.mkv](demo录屏.mkv)

