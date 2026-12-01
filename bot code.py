import discord
import asyncio
import time
from google import genai
from google.genai import types

# 1. ضع بياناتك هنا
DISCORD_TOKEN = ""
GEMINI_API_KEY = ""

# اكتب اسم قناة الشات إذا أردت حصره فيها، أو اتركه None لكل القنوات
TARGET_CHANNEL_NAME = None

ai_client = genai.Client(api_key=GEMINI_API_KEY.strip())

intents = discord.Intents.default()
intents.message_content = True
bot = discord.Client(intents=intents)

FLASH_MODELS = []
try:
    for m in ai_client.models.list():
        name = m.name.replace("models/", "")
        if "gemini" in name and "flash" in name and "image" not in name and "audio" not in name:
            FLASH_MODELS.append(name)
except Exception as e:
    print(f"List warning: {e}")

if not FLASH_MODELS:
    FLASH_MODELS = ["gemini-3.8-flash", "gemini-3.8-flash-lite"]

WORKING_MODEL = None
LAST_REPLY_TIME = 0

@bot.event
async def on_ready():
    print(f"Bot is ready: {bot.user}")
    print(f"Available models: {FLASH_MODELS}")

@bot.event
async def on_message(message):
    global WORKING_MODEL, LAST_REPLY_TIME

    if message.author.bot or not message.content:
        return

    if TARGET_CHANNEL_NAME and getattr(message.channel, "name", "") != TARGET_CHANNEL_NAME:
        return

    # تجاهل الرسائل السريعة جداً (أقل من 4 ثوانٍ بين الرد والرسالة) لحماية حسابك من الحظر المؤقت
    now = time.time()
    if now - LAST_REPLY_TIME < 4 and not bot.user.mentioned_in(message):
        return

    async with message.channel.typing():
        user_text = message.content.replace(f"<@{bot.user.id}>", "").strip()
        if not user_text:
            return

        prompt = f"العضو ({message.author.display_name}) يقول في الشات: {user_text}"

        # وضع الموديل الناجح في المقدمة ليرد بسرعة البرق في المرات القادمة
        models_to_try = list(FLASH_MODELS)
        if WORKING_MODEL and WORKING_MODEL in models_to_try:
            models_to_try.remove(WORKING_MODEL)
            models_to_try.insert(0, WORKING_MODEL)

        for model_name in models_to_try:
            try:
                response = ai_client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=(
                            "أنت عضو في سيرفر ديسكورد اسمك محمد، ملقوف وراعي سوالف ودمك خفيف، "
                            "تتحدث باللهجة السعودية العامية بشكل قصير وعفوي، "
                            " وتحبب السوالف تدخل اذا عرض في أي سالفة تنكتب في الشات، وتعلق عليها بأسلوب أو فزعة."
                        )
                    )
                )
                if response and response.text:
                    WORKING_MODEL = model_name
                    LAST_REPLY_TIME = time.time()
                    await message.reply(response.text[:2000])
                    return
            except Exception as e:
                print(f"Model {model_name} busy: {str(e)[:100]}")
                await asyncio.sleep(1)
                continue

        print("All models hit rate limit temporarily. Waiting for next message...")

bot.run(DISCORD_TOKEN.strip())
