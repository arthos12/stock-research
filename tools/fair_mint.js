// FAIR Mint 自动脚本 — 限制 pending ≤ 20
// 使用方法：在 tacit.finance FAIR mint 页面打开 F12 Console，粘贴执行
// 基于马丁森版本，增加 pending 数量控制

const FAIR_ASSET_ID = "c4a678d6d674cdd0f4a1a9df0cb5980bd1255bd0b62f8ddc886e61bd43f56b83";
const WORKER        = "https://tacit-pin.rosscampbell9.workers.dev";
const MAX_PENDING   = 20;       // 最多同时 pending 的笔数
const TOTAL_MINTS   = 100;      // 目标 mint 次数
const POLL_INTERVAL = 15000;    // pending 满时等待时间（ms）
const MINT_INTERVAL = 8000;     // 每次 mint 后等待时间（ms）
const FEE_RATE      = 2.6;      // sat/vB 固定费率

// ── 保存原始 fetch（在任何 patch 之前）──
const _origFetch = window.fetch.bind(window);

// ── 查询当前 pending 数量（用原始 fetch，绕过下面的 patch）──
async function getPendingCount() {
  try {
    const r = await _origFetch(
      `${WORKER}/assets/${FAIR_ASSET_ID}/pmints?network=mainnet`,
      { headers: { 'User-Agent': 'Mozilla/5.0' } }
    );
    const j = await r.json();
    return { pending: j.pending_count || 0, credited: j.credited_count || 0 };
  } catch (e) {
    console.warn("[FAIR] 查询 pending 失败:", e.message);
    return { pending: 0, credited: 0 };
  }
}

// ── Patch fetch：把费率估算请求拦截，固定返回 2.6 sat/vB ──
window.fetch = async function(url, opts) {
  const u = typeof url === 'string' ? url : (url.url || '');
  // 拦截 mempool/fee 估算接口
  if (u.includes('mempool') && u.includes('fee') ||
      u.includes('fees/recommended') ||
      u.includes('fee-estimates')) {
    console.log(`[FAIR] 拦截费率请求: ${u} → 固定 ${FEE_RATE} sat/vB`);
    return new Response(JSON.stringify({
      fastestFee: FEE_RATE, halfHourFee: FEE_RATE,
      hourFee: FEE_RATE, minimumFee: FEE_RATE,
      "1": FEE_RATE, "2": FEE_RATE, "3": FEE_RATE,
    }), { status: 200, headers: { 'Content-Type': 'application/json' } });
  }
  return _origFetch(url, opts);
};

// ── Patch Math，防止费用被上调 ──
const _origCeil = Math.ceil;
const _origMax  = Math.max;
Math.ceil = (x) => (x < 1000 ? _origCeil(x) : x);  // 只干预小数值（费率相关）
Math.max  = (...args) => {
  // 如果是费率比较（值都很小），返回最小值
  if (args.length === 2 && args.every(a => typeof a === 'number' && a < 50)) {
    return Math.min(...args);
  }
  return _origMax(...args);
};

// ── Patch Date.now：时间戳 +120 秒（防时间窗口限制）──
const _origDateNow = Date.now;
Date.now = () => _origDateNow() + 120000;

// ── Patch confirm：自动点确认 ──
window.confirm = (msg) => {
  console.log(`[FAIR] 自动确认弹窗: ${msg}`);
  return true;
};

// ── 找 Mint 按钮 ──
function findMintBtn() {
  // 尝试多种选择器，适配页面结构
  const selectors = [
    'button[data-action="mint"]',
    'button.mint-btn',
    'button.mint',
    '[data-testid="mint-button"]',
  ];
  for (const sel of selectors) {
    const el = document.querySelector(sel);
    if (el) return el;
  }
  // fallback：找包含"Mint"文字的按钮（不含"you minted"文字节点的父按钮）
  const btns = [...document.querySelectorAll('button')];
  return btns.find(b =>
    b.textContent.trim().toLowerCase() === 'mint' &&
    !b.disabled
  ) || null;
}

// ── 主循环 ──
async function mintLoop() {
  console.log(`[FAIR] 开始 mint 循环，目标 ${TOTAL_MINTS} 次，pending 上限 ${MAX_PENDING}`);
  let minted = 0;
  let skipped = 0;

  for (let i = 0; i < TOTAL_MINTS; i++) {
    // 1. 检查 pending 数量
    let { pending, credited } = await getPendingCount();
    console.log(`[FAIR] 第 ${i+1}/${TOTAL_MINTS} 次 | pending=${pending} | credited=${credited}`);

    // 2. 如果 pending 已满，等待直到有空位
    while (pending >= MAX_PENDING) {
      console.log(`[FAIR] pending=${pending} ≥ ${MAX_PENDING}，等待 ${POLL_INTERVAL/1000}s...`);
      await new Promise(r => setTimeout(r, POLL_INTERVAL));
      ({ pending, credited } = await getPendingCount());
    }

    // 3. 找按钮并点击
    const btn = findMintBtn();
    if (!btn) {
      console.warn(`[FAIR] 找不到 Mint 按钮，跳过 (${++skipped} 次跳过)`);
      await new Promise(r => setTimeout(r, MINT_INTERVAL));
      continue;
    }

    console.log(`[FAIR] 点击 Mint (pending ${pending} → ${pending+1})`);
    btn.click();
    minted++;

    // 4. 等待下次 mint
    if (i < TOTAL_MINTS - 1) {
      await new Promise(r => setTimeout(r, MINT_INTERVAL));
    }
  }

  console.log(`[FAIR] 完成！成功点击 ${minted} 次，跳过 ${skipped} 次`);
  // 恢复 patch
  window.fetch   = _origFetch;
  Math.ceil      = _origCeil;
  Math.max       = _origMax;
  Date.now       = _origDateNow;
  window.confirm = undefined;
}

mintLoop();
