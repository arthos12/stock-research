from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time

TWEET_TEXT = "Hello from Python!"

options = Options()
options.binary_location = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
options.add_argument(r"--user-data-dir=D:\大王\Chrome browser\10")
options.add_argument("--profile-directory=Default")

driver = webdriver.Chrome(options=options)
wait = WebDriverWait(driver, 15)

driver.get("https://x.com/home")
print("请检查浏览器，如有验证请手动完成，完成后等待继续...")
time.sleep(20)

# 点击发推框
tweet_box = wait.until(EC.presence_of_element_located((By.XPATH, '//div[@data-testid="tweetTextarea_0"]')))
tweet_box.click()
tweet_box.send_keys(TWEET_TEXT)
time.sleep(1)

# 发送推文
submit_btn = wait.until(EC.element_to_be_clickable((By.XPATH, '//button[@data-testid="tweetButtonInline"]')))
submit_btn.click()
time.sleep(2)

print("发推成功！")
driver.quit()
