import tweepy

# 替换为你的真实密钥
API_KEY = "gbTa4Xs2JhxKeVjufY9E0hWZw"
API_SECRET = "aevdOcNeTMEKOKcfTM6KLwq6Z1Sc3XscOGCZWGEMePJ0XJhrdC"
ACCESS_TOKEN = "951584281-TgRaJoB0fJ4zTvjMzGZE7MiGAD0Pl2zG5So5BdPX"
ACCESS_TOKEN_SECRET = "AvWnolONmPtSZrS48K1HDe9kZ9tr81zLVpHK3sLnnt8iJ"
 


client = tweepy.Client(
    consumer_key=API_KEY,
    consumer_secret=API_SECRET,
    access_token=ACCESS_TOKEN,
    access_token_secret=ACCESS_TOKEN_SECRET
)

text = "Hello from Python!"
response = client.create_tweet(text=text)
print(f"发推成功！推文ID: {response.data['id']}")
