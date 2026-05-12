import sys
sys.path.insert(0, 'D:/project')
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from config import AUTH_TOKEN
import time

TWEET_TEXT = "$flork — 太空狗的龙二\n\n老大涨它飞，老大跌它也不客气\n风险极大，但机会也极大\n\nCA: 0xce82213c4bae42e1c04880ea64a53eef73e195de"

options = Options()
options.binary_location = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
options.add_argument("--headless")
options.add_argument("--disable-blink-features=AutomationControlled")
options.add_experimental_option("excludeSwitches", ["enable-automation"])

driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, 30)

driver.get("https://x.com")
driver.add_cookie({"name": "auth_token", "value": AUTH_TOKEN, "domain": ".x.com"})

driver.get("https://x.com/home")
time.sleep(8)

try:
    tweet_box = wait.until(EC.element_to_be_clickable((By.XPATH, '//div[@data-testid="tweetTextarea_0"]')))
    tweet_box.click()
    tweet_box.send_keys(TWEET_TEXT)
    time.sleep(2)

    submit_btn = wait.until(EC.element_to_be_clickable((By.XPATH, '//button[@data-testid="tweetButtonInline"]')))
    submit_btn.click()
    time.sleep(3)

    print("发推成功！")
except Exception as e:
    print(f"失败：{e}")

driver.quit()
