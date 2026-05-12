#!/usr/bin/env python3
"""
tacit.finance FAIR mint x1 — Selenium 自动化
使用现有 Chrome profile（钱包已连接），直接点 Mint 按钮
"""
import sys, io, time, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

CHROME_PROFILE = os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\User Data")
FAIR_URL = "https://tacit.finance/#tab=discover"
ASSET_ID = "c4a678d6d674cdd0f4a1a9df0cb5980bd1255bd0b62f8ddc886e61bd43f56b83"

def find_mint_button(driver):
    """找到 FAIR 资产的 Mint 按钮"""
    btns = driver.find_elements(By.TAG_NAME, 'button')
    for btn in btns:
        try:
            txt = btn.text.strip().lower()
            if txt == 'mint' and btn.is_enabled():
                return btn
        except:
            pass
    return None

def auto_confirm(driver):
    """注入自动确认 patch"""
    driver.execute_script("window._origConfirm = window.confirm; window.confirm = () => true;")

def restore_confirm(driver):
    driver.execute_script("if(window._origConfirm) window.confirm = window._origConfirm;")

def main():
    print("[*] 启动 Chrome（使用现有 profile，保留登录状态）...")
    opts = uc.ChromeOptions()
    opts.add_argument(f"--user-data-dir={CHROME_PROFILE}")
    opts.add_argument("--profile-directory=Default")
    opts.add_argument("--no-first-run")
    opts.add_argument("--no-default-browser-check")

    driver = uc.Chrome(options=opts)
    wait = WebDriverWait(driver, 20)

    try:
        print(f"[*] 打开 tacit.finance...")
        driver.get(FAIR_URL)
        time.sleep(4)

        # 检查页面是否包含 FAIR 资产
        page = driver.page_source
        if 'FAIR' not in page and 'c4a678d6d674' not in page:
            print("[!] 页面未找到 FAIR 资产，尝试搜索...")

        print("[*] 当前页面 title:", driver.title)
        print("[*] 当前 URL:", driver.current_url)

        # 找 Mint 按钮
        btn = find_mint_button(driver)
        if not btn:
            print("[!] 未找到 Mint 按钮，打印所有按钮文字:")
            for b in driver.find_elements(By.TAG_NAME, 'button'):
                try: print(f"    [{b.text.strip()[:40]}]")
                except: pass
            input("请手动导航到 FAIR mint 页面后按回车继续...")
            btn = find_mint_button(driver)

        if not btn:
            print("[X] 仍然找不到 Mint 按钮，退出")
            return

        print(f"[*] 找到 Mint 按钮，注入 confirm patch...")
        auto_confirm(driver)
        time.sleep(0.5)

        print("[*] 点击 Mint...")
        driver.execute_script("arguments[0].click();", btn)
        time.sleep(5)

        # 捕获页面变化
        print("[*] 点击后页面状态...")
        btns_after = driver.find_elements(By.TAG_NAME, 'button')
        for b in btns_after:
            try:
                t = b.text.strip()
                if t and len(t) < 60:
                    print(f"    [{t}]")
            except: pass

        restore_confirm(driver)
        print("[+] 完成！等待交易出现...")
        time.sleep(8)

        # 截图保存
        driver.save_screenshot("D:/project/mint_result.png")
        print("[+] 截图保存到 D:/project/mint_result.png")

    finally:
        input("按回车关闭浏览器...")
        driver.quit()

if __name__ == "__main__":
    main()
