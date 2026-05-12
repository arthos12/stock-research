import sys
sys.path.insert(0, 'D:/project')
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from config import AUTH_TOKEN
import time

TARGET = "elonmusk"

options = Options()
options.binary_location = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
options.add_argument("--headless")
options.add_argument("--disable-blink-features=AutomationControlled")

driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, 30)

# 先访问推特设置 cookie
driver.get("https://x.com")
driver.add_cookie({"name": "auth_token", "value": AUTH_TOKEN, "domain": ".x.com"})

print(f"正在加载 {TARGET} 的页面...")
driver.get(f"https://x.com/{TARGET}")
time.sleep(10)

print(f"页面标题：{driver.title}")

tweets = driver.find_elements(By.XPATH, '//div[@data-testid="tweetText"]')

if tweets:
    with open("tweets.txt", "w", encoding="utf-8") as f:
        f.write(f"找到 {len(tweets)} 条推文：\n\n")
        for i, tweet in enumerate(tweets[:10], 1):
            f.write(f"{i}. {tweet.text}\n\n")
    print(f"成功！找到 {len(tweets)} 条推文，已保存到 tweets.txt")
else:
    print("没有找到推文")
    print(f"当前URL：{driver.current_url}")

driver.quit()
