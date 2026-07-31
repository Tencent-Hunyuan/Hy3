# 体内归途 — 3D 细胞城市防癌科普游戏

**项目仓库**：https://github.com/xiangRose/body-journey

**演示视频**：https://www.bilibili.com/video/BV15gGP6KEg3

## 简介

《体内归途》是一款可探索的 3D 细胞城市互动科普游戏。玩家在体内世界穿梭五个器官区域，通过小精灵「芽芽」记录每日生活，由 Hy3 分析并规划体内巡检路线；还可向「巨噬细胞导师」自由提问，回答会结合今日生活习惯个性化回复。

## 两个端到端 Demo 流程

1. **今日生活分析**：芽芽填写饮食/运动/睡眠 → Hy3 生成摘要、建议、巡检站点 → 3D 世界生成巡检路线
2. **问导师**：左下角打开导师面板自由提问 → Hy3 结合当前器官场景与今日习惯进行防癌科普

## Hy3 调用

全程通过 TokenHub OpenAI 兼容 API，不训练/微调/本地推理：

| API | 用途 |
|-----|------|
| `POST /api/daily-report` | 今日生活分析 + 巡检站规划 |
| `POST /api/spirit-chat` | 芽芽对话 |
| `POST /api/mentor-chat` | 导师问答（结合习惯个性化） |

## 技术栈

Vue 3 · TypeScript · Three.js · Vite · Express · Hy3 (TokenHub)

## 运行

```bash
git clone https://github.com/xiangRose/body-journey.git
cd body-journey
npm run install:all
cp server/.env.example server/.env
npm start          # 终端 1：后端 :3000
npm run dev        # 终端 2：前端 :5173
```

## CodeBuddy协作
使用 CodeBuddy / WorkBuddy 进行 vibe coding，详见项目 README。
