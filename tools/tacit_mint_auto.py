#!/usr/bin/env python3
"""
tacit.finance FAIR mint 自动化
流程：加载私钥 → 加密注入 localStorage → JS 解锁钱包 → 点 Mint
"""
import sys, io, os, time, json, secrets
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from dotenv import load_dotenv
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By

# ── 配置 ──
ENV_FILE   = r"D:\project\.env\tacit_wallet2.env"
TEMP_PASS  = "tacit_auto_2026"   # 临时解锁密码，仅本次会话
FAIR_URL   = "https://tacit.finance/#tab=discover"
ASSET_ID   = "c4a678d6d674cdd0f4a1a9df0cb5980bd1255bd0b62f8ddc886e61bd43f56b83"
MINT_COUNT = 0  # 查余额用，不 mint

# ── 1. 加载私钥（不打印）──
load_dotenv(ENV_FILE)
priv_hex = os.environ.get("TACIT_PRIV_HEX", "")
if not priv_hex:
    print("[X] TACIT_PRIV_HEX 未找到")
    sys.exit(1)
priv_bytes = bytes.fromhex(priv_hex)
print("[*] 私钥已加载（不显示）")

# ── 2. 用 PBKDF2 + AES-GCM 加密（与 tacit.js 格式完全相同）──
PBKDF2_ITER = 600000

def encrypt_privkey(priv_b: bytes, passphrase: str) -> str:
    salt = secrets.token_bytes(16)
    iv   = secrets.token_bytes(12)
    pw   = passphrase.encode()
    kdf  = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32,
                       salt=salt, iterations=PBKDF2_ITER)
    key  = kdf.derive(pw)
    ct   = AESGCM(key).encrypt(iv, priv_b, None)
    return json.dumps({
        "v": 1, "kdf": "pbkdf2", "iter": PBKDF2_ITER,
        "salt": salt.hex(), "iv": iv.hex(),
        "ct": ct.hex(),
    })

print("[*] 加密私钥中（PBKDF2 600k 轮，约 3-5 秒）...")
blob = encrypt_privkey(priv_bytes, TEMP_PASS)
print("[*] 加密完成")

# ── 3. 构建 JS：注入 localStorage + 解锁 + Mint ──
WALLET_KEY = "tacit-wallet-v1:mainnet"
NET_KEY    = "tacit-net-v1"

inject_js = f"""
(async () => {{
  // 注入加密钱包 blob
  localStorage.setItem({json.dumps(WALLET_KEY)}, {json.dumps(blob)});
  localStorage.setItem({json.dumps(NET_KEY)}, 'mainnet');
  localStorage.setItem('tacit-mainnet-consented-v1', '1');
  console.log('[AUTO] localStorage 注入完成，重载页面...');
}})();
"""

unlock_js = f"""
(async () => {{
  // tacit.js 解锁：在 #wallet-passphrase 输入框填入密码后触发 submit
  const inp = document.querySelector('#wallet-passphrase, input[type=password], input[placeholder*="pass"]');
  if (inp) {{
    inp.value = {json.dumps(TEMP_PASS)};
    inp.dispatchEvent(new Event('input', {{bubbles:true}}));
    inp.dispatchEvent(new Event('change', {{bubbles:true}}));
    const form = inp.closest('form');
    if (form) form.dispatchEvent(new Event('submit', {{bubbles:true, cancelable:true}}));
    const btn = document.querySelector('button[type=submit], button.unlock-btn');
    if (btn) btn.click();
    console.log('[AUTO] 密码已填入并提交');
  }} else {{
    console.warn('[AUTO] 未找到密码输入框');
  }}
}})();
"""

ASSET_SHORT = ASSET_ID[:12]  # c4a678d6d674
mint_js = f"""
(async () => {{
  window.confirm = () => true;
  // 找包含 FAIR 资产 ID 前缀的行，然后找该行内的 MINT 按钮
  const allText = [...document.querySelectorAll('*')];
  let fairRow = null;
  for (const el of allText) {{
    if (el.children.length === 0 && el.textContent.includes('{ASSET_SHORT}')) {{
      // 向上找到包含按钮的父容器
      let p = el.parentElement;
      for (let i = 0; i < 6; i++) {{
        if (!p) break;
        const btn = p.querySelector('button');
        if (btn && btn.textContent.trim().toUpperCase().startsWith('MINT')) {{
          fairRow = p;
          break;
        }}
        p = p.parentElement;
      }}
      if (fairRow) break;
    }}
  }}
  if (!fairRow) {{
    console.error('[AUTO] 找不到 FAIR 资产行');
    return;
  }}
  const btn = fairRow.querySelector('button');
  if (!btn || btn.disabled) {{
    console.error('[AUTO] FAIR Mint 按钮不可用:', btn?.textContent);
    return;
  }}
  console.log('[AUTO] 点击 FAIR MINT 按钮:', btn.textContent);
  btn.scrollIntoView();
  btn.click();
}})();
"""

# ── 4. 启动 Chrome（全新 profile，无干扰）──
print("[*] 启动 Chrome（新 profile）...")
opts = uc.ChromeOptions()
opts.add_argument("--no-first-run")
opts.add_argument("--no-default-browser-check")
opts.add_argument("--disable-blink-features=AutomationControlled")

driver = uc.Chrome(options=opts, version_main=147)

try:
    print(f"[*] 打开 {FAIR_URL}")
    driver.get(FAIR_URL)
    time.sleep(3)

    print("[*] 注入钱包到 localStorage...")
    driver.execute_script(inject_js)
    time.sleep(0.5)

    print("[*] 重载页面以让 tacit.js 读取钱包...")
    driver.refresh()
    time.sleep(4)

    print("[*] 尝试解锁钱包...")
    driver.save_screenshot("D:/project/step1_unlock.png")
    print("[*] 截图：step1_unlock.png")

    # 等待密码框出现并用 JS 填入（绕过 modal 拦截）
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.webdriver.common.action_chains import ActionChains
    from selenium.webdriver.common.keys import Keys
    try:
        wait = WebDriverWait(driver, 10)
        wait.until(EC.presence_of_element_located(
            (By.CSS_SELECTOR, 'input[type="password"]')
        ))
        time.sleep(1)  # 等动画完成

        # 找出所有可见的 input 元素
        inputs_info = driver.execute_script("""
            const all = [...document.querySelectorAll('input')];
            return all.map(el => {
                const r = el.getBoundingClientRect();
                return {type: el.type, w: r.width, h: r.height,
                        x: r.x, y: r.y, vis: r.width > 0 && r.height > 0};
            });
        """)
        print(f"[*] 所有 input: {inputs_info}")

        # 找第一个可见的 input（有宽高）
        visible_input_idx = driver.execute_script("""
            const all = [...document.querySelectorAll('input')];
            const idx = all.findIndex(el => {
                const r = el.getBoundingClientRect();
                return r.width > 0 && r.height > 0;
            });
            if (idx >= 0) {
                const el = all[idx];
                el.focus();
                el.click();
            }
            return idx;
        """)
        print(f"[*] 可见 input 索引: {visible_input_idx}")
        time.sleep(0.3)

        if visible_input_idx >= 0:
            from selenium.webdriver.common.action_chains import ActionChains
            all_inputs = driver.find_elements(By.TAG_NAME, 'input')
            if visible_input_idx < len(all_inputs):
                inp = all_inputs[visible_input_idx]
                ActionChains(driver).send_keys(TEMP_PASS).perform()
                time.sleep(0.3)

        # 点 UNLOCK
        driver.execute_script("""
            const btns = [...document.querySelectorAll('button')];
            const btn = btns.find(b => b.textContent.trim().toUpperCase() === 'UNLOCK');
            if (btn) btn.click();
        """)
        print("[*] 密码已填入，UNLOCK 已点击")
        time.sleep(4)
    except Exception as e:
        print(f"[!] 解锁失败: {e}")

    # 先查 WALLET 标签里的地址和余额
    print("[*] 查看 WALLET 标签（地址/余额）...")
    driver.execute_script("location.hash = '#tab=wallet';")
    time.sleep(3)
    driver.save_screenshot("D:/project/step1b_wallet.png")
    wallet_info = driver.execute_script("""
        // 找地址显示元素
        const els = [...document.querySelectorAll('*')];
        const addrEl = els.find(e => e.children.length === 0 &&
            /^(bc1|tb1)[a-z0-9]{20,}$/.test(e.textContent.trim()));
        const balEl = els.find(e => e.children.length === 0 &&
            /\\d+\\s*sat/.test(e.textContent));
        return {
            address: addrEl ? addrEl.textContent.trim() : null,
            balance: balEl ? balEl.textContent.trim() : null,
        };
    """)
    print(f"[*] 钱包地址: {wallet_info.get('address')}")
    print(f"[*] 钱包余额: {wallet_info.get('balance')}")

    # 用 JS hash 导航到 FAIR 资产
    print("[*] 切换到 FAIR 资产（JS hash 导航，不重载页面）...")
    driver.execute_script(f"location.hash = '#tab=discover&aid={ASSET_ID}';")
    time.sleep(4)
    driver.save_screenshot("D:/project/step1c_fair_page.png")
    print("[*] 截图：step1c_fair_page.png")

    # 处理首次登录的"Save private key"弹窗
    from selenium.common.exceptions import UnexpectedAlertPresentException, NoAlertPresentException
    try:
        alert = driver.switch_to.alert
        alert_text = alert.text
        print(f"[*] 弹窗: {alert_text[:80]}...")
        alert.accept()
        print("[*] 弹窗已接受")
        time.sleep(1)
    except NoAlertPresentException:
        pass

    print(f"[*] 执行 Mint x{MINT_COUNT}...")
    for i in range(MINT_COUNT):
        try:
            driver.execute_script(mint_js)
        except UnexpectedAlertPresentException:
            # 可能出现确认弹窗，接受它
            try:
                driver.switch_to.alert.accept()
                time.sleep(0.5)
                driver.execute_script(mint_js)
            except:
                pass
        print(f"[*] Mint {i+1}/{MINT_COUNT} 点击")
        time.sleep(8)

    # 接受可能的确认弹窗
    try:
        alert = driver.switch_to.alert
        print(f"[*] Mint 后弹窗: {alert.text[:80]}")
        alert.accept()
    except NoAlertPresentException:
        pass

    driver.save_screenshot("D:/project/step2_minted.png")
    print("[+] 截图：step2_minted.png")
    print("[+] 完成！查看截图确认结果")

    time.sleep(10)

finally:
    driver.quit()
    print("[*] 浏览器已关闭")
