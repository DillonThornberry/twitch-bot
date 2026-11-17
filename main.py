
import asyncio
import json
import time
from datetime import datetime, timezone
from pathlib import Path
import aiohttp
from os import getenv
from dotenv import load_dotenv
from WS import TwitchWS
from DB import DB

load_dotenv()

# Twitch configuration
TWITCH_CLIENT_ID = getenv('TWITCH_CLIENT_ID')
TWITCH_TOKEN = getenv('TWITCH_TOKEN')
TWITCH_BROADCASTER_ID = getenv('TWITCH_BROADCASTER_ID')

BOT_CLIENT_ID = getenv('BOT_CLIENT_ID')
BOT_TOKEN = getenv('BOT_TOKEN')
BOT_USER_ID = getenv('BOT_USER_ID')

HTTP_SESSION = None


# EventSub subscriptions

channelPointSubscription = {
    "type": "channel.channel_points_custom_reward_redemption.add",
    "version": "1",
    "condition": {
        "broadcaster_user_id": TWITCH_BROADCASTER_ID
    }
}

whisperSubscription = {
    "type": "user.whisper.message",
    "version": "1",
    "condition": {
        "user_id": BOT_USER_ID
    }
}

chatSubscription = {
    "type": "channel.chat.message",
    "version": "1",
    "condition": {
        "broadcaster_user_id": TWITCH_BROADCASTER_ID,
        "user_id": BOT_USER_ID
    }
}


# Twitch chat API

async def sendChatMessage(message):

    response = await HTTP_SESSION.post(
        "https://api.twitch.tv/helix/chat/messages",
        headers={
            "Client-Id": BOT_CLIENT_ID,
            "Authorization": f"Bearer {BOT_TOKEN}",
            "Content-Type": "application/json"
        },
        json={
            "broadcaster_id": TWITCH_BROADCASTER_ID,
            "sender_id": BOT_USER_ID,
            "message": message
        }
    )

    result = None if response.status == 204 else await response.json()

    if response.status >= 400:
        print("Chat message failed:", result)


async def spamMessage(message):
    for _ in range(10):
        await sendChatMessage(message)


async def spamMessageRedemption(event):
    for _ in range(10):
        await sendChatMessage(event["user_input"])


async def secretWordRedemption(eventData):
    print("secret word redemption")

    user = eventData["user_name"]

    await sendChatMessage(
        f"{user} whisper me (Robot_Ape) your secret word"
    )


# Database (JSON file persistence)

# class DB:

#     def __init__(self, filename="secret_words.json"):
#         self.filename = Path(filename)

#     def get(self, key):
#         if not self.filename.exists():
#             return None

#         with open(self.filename, "r") as file:
#             data = json.load(file)

#         return data.get(key)

#     def set(self, key, value):
#         data = {}

#         if self.filename.exists():
#             with open(self.filename, "r") as file:
#                 data = json.load(file)

#         data[key] = value

#         with open(self.filename, "w") as file:
#             json.dump(data, file, indent=4)


# Secret word handler

class SecretWordHandler:

    def __init__(self):
        self.secretWordData = db.get_all_words() or []

    async def secretWordRedemption(self, user):

        # if user not in self.secretWordData:
        #     self.secretWordData[user] = {
        #         "awaitingWord": True,
        #         "secretWords": []
        #     }
        # else:
        #     self.secretWordData[user]["awaitingWord"] = True

        db.update_user_flag(user, True)

        # db.set("secretWordData", self.secretWordData)

        await sendChatMessage(
            f"{user} whisper me (Robot_Ape) your secret word"
        )

        # print(self.secretWordData)

    async def botWhisper(self, message, user):

        if not db.get_awaiting_flag(user):
            return

        secretWord = message.strip().split()[0] if message.strip() else ""

        if not secretWord or not len(secretWord):
            return

        # self.secretWordData[user]["secretWords"].append({
        #     "word": secretWord,
        #     "timestamp": int(time.time() * 1000)
        # })

        db.add_secret_word(secretWord, user)

        db.update_user_flag(user, False)

        self.secretWordData = db.get_all_words()


        await sendChatMessage(
            f"{user} your secret word has been set"
        )

    async def chatMessage(self, message, user):
        if message.startswith('!secretword'):
            return await self.secret_word_command(user)

        for word_obj in self.secretWordData:
            if word_obj['word'] in message: # If a secret word is found
                db.increment_words_found(user) # User count goes up
                await sendChatMessage(f'{user} found a secret word: "{word_obj['word']}" set by {word_obj['setBy']} on {word_obj['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}. They have found {db.get_words_found(user)} secret words in this channel.')
                db.delete_secret_word(word_obj['word']) # Remove word from list
                self.secretWordData = db.get_all_words() # Reupdate secret word list


    async def secret_word_command(self, user):
        intro = 'Robot_Ape is waiting for you to whisper a secret word' if db.get_awaiting_flag(user) else 'Use the channel points reward to set secret words in this chat'
        await sendChatMessage(f'{intro}. There are currently {len(self.secretWordData)} secret words hidden in the chat now, and {len([word for word in self.secretWordData if word['setBy'] == user])} were set by you. You have found {db.get_words_found(user)} secret words so far.')


# Event handlers

async def streamerSubEventHandler(eventData, subscriptionType):

    if subscriptionType == "channel.channel_points_custom_reward_redemption.add":

        rewardName = eventData["reward"]["title"]
        redeemedUser = eventData["user_name"]
        userInput = eventData["user_input"]

        if rewardName == "Spam a message 10 times in chat":
            await spamMessage(userInput)

        elif rewardName == "Set a secret word":
            await secretWordHandler.secretWordRedemption(redeemedUser)


async def botSubEventHandler(eventData, subscriptionType):

    if subscriptionType == "user.whisper.message":

        from_user = eventData["from_user_name"]
        message = eventData["whisper"]["text"]

        await secretWordHandler.botWhisper(message, from_user)

    elif subscriptionType == "channel.chat.message":

        from_user = eventData["chatter_user_name"]
        message = eventData["message"]["text"]

        if from_user == "Robot_Ape":
            return

        await secretWordHandler.chatMessage(message, from_user)


# Initialize objects

db = DB()
secretWordHandler = SecretWordHandler()


# Main

async def main():

    global HTTP_SESSION

    async with aiohttp.ClientSession() as session:

        HTTP_SESSION = session

        streamerWS = TwitchWS(
            TWITCH_CLIENT_ID,
            TWITCH_TOKEN,
            [channelPointSubscription],
            streamerSubEventHandler
        )

        botWS = TwitchWS(
            BOT_CLIENT_ID,
            BOT_TOKEN,
            [whisperSubscription, chatSubscription],
            botSubEventHandler
        )

        await asyncio.gather(
            streamerWS.connect(),
            botWS.connect()
        )


if __name__ == "__main__":
    asyncio.run(main())
