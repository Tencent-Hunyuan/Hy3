(() => {
  'use strict';

  const canvas = document.getElementById('game');
  const ctx = canvas.getContext('2d');

  const scoreEl = document.getElementById('score');
  const bestEl = document.getElementById('best');
  const overlay = document.getElementById('overlay');
  const gameoverEl = document.getElementById('gameover');
  const finalScoreEl = document.getElementById('final-score');
  const finalBestEl = document.getElementById('final-best');
  const startBtn = document.getElementById('start-btn');
  const restartBtn = document.getElementById('restart-btn');

  // 逻辑分辨率（设计尺寸），实际渲染按设备像素比缩放
  const W = 400;
  const H = 600;

  let dpr = Math.max(1, window.devicePixelRatio || 1);

  function resize() {
    const wrap = document.getElementById('game-wrap');
    const availW = wrap.clientWidth;
    const availH = wrap.clientHeight;
    // 保持 2:3 比例，适配屏幕
    let scale = Math.min(availW / W, availH / H);
    const cssW = W * scale;
    const cssH = H * scale;
    canvas.style.width = cssW + 'px';
    canvas.style.height = cssH + 'px';
    canvas.width = Math.round(cssW * dpr);
    canvas.height = Math.round(cssH * dpr);
    ctx.setTransform(dpr * scale, 0, 0, dpr * scale, 0, 0);
  }
  window.addEventListener('resize', resize);

  // 游戏状态
  const STATE = { READY: 0, AIM: 1, JUMP: 2, OVER: 3 };
  let state = STATE.READY;

  let score = 0;
  let best = Number(localStorage.getItem('jump_best') || 0);
  bestEl.textContent = best;

  // 棋子
  const player = {
    x: 0,
    y: 0,        // 棋子底部（站立点）y
    r: 12,       // 半径
    vy: 0,
    vx: 0,
    squash: 0,   // 蓄力压缩量
    rotation: 0,
  };

  // 方块列表
  let blocks = [];
  let targetBlock = null;  // 当前要跳到的下一个方块
  let blockColors = ['#ff9a5a', '#5ac8fa', '#a0e57a', '#ffd166', '#c792ea', '#ff6a88'];

  let cameraX = 0;       // 摄像机偏移
  let charging = false;
  let chargePower = 0;   // 0..1
  let lastTime = 0;

  const GRAVITY = 0.55;
  const MAX_POWER = 1;
  const POWER_SPEED = 0.025; // 每帧蓄力增量（约 0.8 秒充满，按键时长≈蓄力值）

  function randRange(a, b) { return a + Math.random() * (b - a); }

  function makeBlock(x, w) {
    const h = randRange(40, 90);
    const color = blockColors[Math.floor(Math.random() * blockColors.length)];
    return { x, w, h, color, topY: H - 120 - h, scored: false };
  }

  // 当前方块与下一个方块之间的间距范围（中心到中心）
  const MIN_GAP = 90;
  const MAX_GAP = 200;

  // 生成"下一个"方块：基于当前最后一个方块，按随机间距生成
  function spawnNextBlock() {
    const last = blocks[blocks.length - 1];
    const gap = randRange(MIN_GAP, MAX_GAP); // 中心间距
    const w = randRange(45, 80);
    const centerX = last.x + last.w / 2 + gap;
    const b = makeBlock(centerX - w / 2, w);
    blocks.push(b);
    return b;
  }

  function resetGame() {
    score = 0;
    scoreEl.textContent = '0';
    cameraX = 0;
    chargePower = 0;
    charging = false;

    blocks = [];
    // 第一个方块（起点）
    const first = makeBlock(80, 70);
    blocks.push(first);
    // 只生成"下一个"方块，其余方块等跳过去后再出现
    targetBlock = spawnNextBlock();

    // 棋子站在第一个方块中心
    player.x = first.x + first.w / 2;
    player.y = first.topY;
    player.vx = 0;
    player.vy = 0;
    player.squash = 0;
    player.rotation = 0;
    state = STATE.READY;
  }

  // 跳到下一个方块后，再生成新的"下一个"方块（即下下个）
  function ensureBlocksAhead() {
    // 保证始终有"下一个方块"可供跳跃
    if (!targetBlock) {
      targetBlock = spawnNextBlock();
    }
    // 只清理已完全离开屏幕左侧的旧方块（保留身后的方块，使过渡自然）
    while (blocks.length > 1 && blocks[0].x + blocks[0].w - cameraX < -60) {
      blocks.shift();
    }
  }

  // 输入处理
  function startCharge() {
    if (state === STATE.READY || state === STATE.AIM) {
      charging = true;
      chargePower = 0;
      state = STATE.AIM;
    }
  }

  function releaseCharge() {
    if (!charging) return;
    charging = false;
    const power = chargePower;
    // 起跳：跳跃长度与按键时长（蓄力）线性匹配
    // 间距范围 90~200，跳跃范围略大(80~230)以留容差，需玩家控制力度
    const jumpDist = 80 + power * 150;
    // 滞空时间随距离变化：距离越远，起跳初速越大、滞空越久
    const airFrames = 24 + power * 16;          // 滞空帧数随蓄力增加
    player.vy = -(GRAVITY * airFrames) / 2;     // 保证落回原高度
    player.vx = jumpDist / airFrames;           // 水平速度 = 距离 / 滞空帧
    player.squash = 0;
    state = STATE.JUMP;
  }

  function pointerDown(e) {
    if (state === STATE.OVER) return;
    e.preventDefault();
    startCharge();
  }
  function pointerUp(e) {
    if (state === STATE.OVER) return;
    e.preventDefault();
    releaseCharge();
  }

  canvas.addEventListener('mousedown', pointerDown);
  window.addEventListener('mouseup', pointerUp);
  canvas.addEventListener('touchstart', pointerDown, { passive: false });
  window.addEventListener('touchend', pointerUp, { passive: false });

  // 键盘空格也可操作
  window.addEventListener('keydown', (e) => {
    if (e.code === 'Space') { e.preventDefault(); startCharge(); }
  });
  window.addEventListener('keyup', (e) => {
    if (e.code === 'Space') { e.preventDefault(); releaseCharge(); }
  });

  function update() {
    if (state === STATE.AIM && charging) {
      chargePower = Math.min(MAX_POWER, chargePower + POWER_SPEED);
      player.squash = chargePower * 8; // 蓄力时压扁
    }

    if (state === STATE.JUMP) {
      player.x += player.vx;
      player.y += player.vy;
      player.vy += GRAVITY;
      player.squash = Math.max(0, player.squash - 0.6);

      // 落点检测：只检测"下一个方块"（targetBlock）
      if (player.vy > 0 && targetBlock) {
        const b = targetBlock;
        const left = b.x;
        const right = b.x + b.w;
        if (player.x >= left && player.x <= right && player.y >= b.topY - 2 && player.y <= b.topY + 14) {
          // 落在下一个方块上
          player.y = b.topY;
          landOnBlock(b);
          return;
        }
        // 越过下一个方块（跳太远）或没跳到 -> 掉落出界
        if (player.x > right + 4 || player.y > H + 40) {
          gameOver();
          return;
        }
      }
      // 仍在空中但已掉出底部
      if (player.y > H + 40) {
        gameOver();
        return;
      }
    }

    // 摄像机：平滑跟随玩家棋子，让玩家始终保持在屏幕左侧约 1/3 处
    // 这样跳跃时下一个方块从右侧自然滑入，落定无硬跳
    const targetCam = player.x - W * 0.32;
    cameraX += (targetCam - cameraX) * 0.1;
    ensureBlocksAhead();
  }

  function landOnBlock(b) {
    // 计分
    const center = b.x + b.w / 2;
    const dist = Math.abs(player.x - center);
    let gained = 1;
    let perfect = false;
    if (dist < b.w * 0.18) {
      gained = 2; // 中心加分
      perfect = true;
    }
    score += gained;
    scoreEl.textContent = score;
    if (score > best) {
      best = score;
      bestEl.textContent = best;
      localStorage.setItem('jump_best', best);
    }
    // 完美落点小特效
    if (perfect) {
      b.flash = 1;
    }
    // 落定后：刚踩过的方块留在身后（由 ensureBlocksAhead 按屏幕位置清理）
    // 把 targetBlock 标记为已踩，并生成新的下一个方块作为新的目标
    b.passed = true;
    targetBlock = spawnNextBlock();
    ensureBlocksAhead();
    state = STATE.READY;
  }

  function gameOver() {
    state = STATE.OVER;
    finalScoreEl.textContent = score;
    finalBestEl.textContent = best;
    gameoverEl.classList.remove('hidden');
  }

  // 绘制
  function drawBlock(b) {
    const x = b.x - cameraX;
    const y = b.topY;
    ctx.save();
    // 阴影
    ctx.fillStyle = 'rgba(0,0,0,0.08)';
    ctx.fillRect(x + 4, y + b.h + 2, b.w, 6);
    // 主体
    ctx.fillStyle = b.color;
    roundRect(x, y, b.w, b.h, 6);
    ctx.fill();
    // 顶面高光
    ctx.fillStyle = 'rgba(255,255,255,0.25)';
    roundRect(x, y, b.w, 10, 6);
    ctx.fill();
    // 完美落点闪光
    if (b.flash > 0) {
      ctx.fillStyle = `rgba(255,255,255,${b.flash * 0.6})`;
      roundRect(x, y, b.w, b.h, 6);
      ctx.fill();
      b.flash -= 0.05;
    }
    ctx.restore();
  }

  function drawPlayer() {
    const x = player.x - cameraX;
    const y = player.y;
    const r = player.r;
    const sq = player.squash;
    ctx.save();
    // 阴影（落在方块上）
    ctx.fillStyle = 'rgba(0,0,0,0.12)';
    ctx.beginPath();
    ctx.ellipse(x, y + 2, r * 0.9, r * 0.35, 0, 0, Math.PI * 2);
    ctx.fill();
    // 身体（蓄力时压扁）
    const bodyH = r * 2 - sq;
    const bodyW = r * 2 + sq * 0.6;
    ctx.fillStyle = '#2b3a55';
    roundRect(x - bodyW / 2, y - bodyH, bodyW, bodyH, r * 0.6);
    ctx.fill();
    // 眼睛
    ctx.fillStyle = '#fff';
    ctx.beginPath();
    ctx.arc(x - r * 0.35, y - bodyH * 0.6, r * 0.22, 0, Math.PI * 2);
    ctx.arc(x + r * 0.35, y - bodyH * 0.6, r * 0.22, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#2b3a55';
    ctx.beginPath();
    ctx.arc(x - r * 0.3, y - bodyH * 0.6, r * 0.1, 0, Math.PI * 2);
    ctx.arc(x + r * 0.4, y - bodyH * 0.6, r * 0.1, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawChargeBar() {
    if (state === STATE.AIM && charging) {
      const x = player.x - cameraX;
      const y = player.y - player.r * 2 - 18;
      const bw = 50, bh = 6;
      ctx.save();
      ctx.fillStyle = 'rgba(0,0,0,0.15)';
      roundRect(x - bw / 2, y, bw, bh, 3); ctx.fill();
      ctx.fillStyle = '#ff6a88';
      roundRect(x - bw / 2, y, bw * chargePower, bh, 3); ctx.fill();
      ctx.restore();
    }
  }

  function roundRect(x, y, w, h, r) {
    r = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
  }

  function render() {
    ctx.clearRect(0, 0, W, H);
    // 远景装饰
    ctx.fillStyle = 'rgba(255,255,255,0.4)';
    for (let i = 0; i < 4; i++) {
      const cx = ((i * 160 - cameraX * 0.3) % (W + 160)) - 80;
      ctx.beginPath();
      ctx.arc(cx, 90 + (i % 2) * 30, 26, 0, Math.PI * 2);
      ctx.fill();
    }
    for (const b of blocks) drawBlock(b);
    drawPlayer();
    drawChargeBar();
  }

  function loop(t) {
    const dt = t - lastTime;
    lastTime = t;
    if (state !== STATE.OVER) update();
    render();
    requestAnimationFrame(loop);
  }

  function startGame() {
    resetGame();
    overlay.classList.add('hidden');
    gameoverEl.classList.add('hidden');
  }

  startBtn.addEventListener('click', startGame);
  restartBtn.addEventListener('click', startGame);

  resize();
  resetGame();
  requestAnimationFrame(loop);
})();
