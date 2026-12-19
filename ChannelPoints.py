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



async def validate():
    headers = {
        "Authorization": f"OAuth {TWITCH_TOKEN}"
    }

    async with aiohttp.ClientSession() as session:
        async with session.get(
            "https://id.twitch.tv/oauth2/validate",
            headers=headers
        ) as response:

            result = await response.json()

            if response.status >= 400:
                raise Exception(json.dumps(result))

            print("Scopes:", result["scopes"])
            print("User ID:", result["user_id"])
            print("Username:", result["login"])
            print("Expires in:", result["expires_in"], "seconds")

            return result

class ChannelPoints():
    rewards = {}
    
    def __init__(self):
        None

    async def get_custom_rewards(self):

        headers = {
            "Client-Id": TWITCH_CLIENT_ID,
            "Authorization": f"Bearer {TWITCH_TOKEN}"
        }

        params = {
            "broadcaster_id": TWITCH_BROADCASTER_ID
        }

        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://api.twitch.tv/helix/channel_points/custom_rewards",
                headers=headers,
                params=params
            ) as response:

                result = await response.json()

                if response.status >= 400:
                    raise Exception(json.dumps(result))

                for r in result["data"]:
                    if r['title'] == 'Set a secret word':
                        self.rewards['secret word'] = r

                    elif r['title'] == 'Spam a message 10 times in chat':
                        self.rewards['spam'] = r

                    elif r['title'] == 'Chat history':
                        self.rewards['history'] = r

    async def get_redemptions(self, reward_id, status="UNFULFILLED"):

        headers = {
            "Client-Id": TWITCH_CLIENT_ID,
            "Authorization": f"Bearer {TWITCH_TOKEN}"
        }

        params = {
            "broadcaster_id": TWITCH_BROADCASTER_ID,
            "reward_id": reward_id,
            "status": status,
            "sort": "NEWEST",
            #"first": 50
        }

        async with aiohttp.ClientSession() as session:
            async with session.get(
                "https://api.twitch.tv/helix/channel_points/custom_rewards/redemptions",
                headers=headers,
                params=params
            ) as response:

                result = await response.json()

                if response.status >= 400:
                    raise Exception(json.dumps(result))

                return result["data"]

    async def create_reward(self, title, cost, prompt=""):

        headers = {
            "Client-Id": TWITCH_CLIENT_ID,
            "Authorization": f"Bearer {TWITCH_TOKEN}",
            "Content-Type": "application/json"
        }

        params = {
            "broadcaster_id": TWITCH_BROADCASTER_ID
        }

        data = {
            "title": title,
            "cost": cost,
            "prompt": prompt
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://api.twitch.tv/helix/channel_points/custom_rewards",
                headers=headers,
                params=params,
                json=data
            ) as response:

                result = await response.json()

                if response.status >= 400:
                    raise Exception(json.dumps(result))

                return result["data"][0]


    async def get_winnable_points(self, user_name):

        user_total = 0
        global_total = 0
        ape_total = 0

        for custom_reward in self.rewards:
            id = self.rewards[custom_reward]['id']
            all_redemptions = await self.get_redemptions(id)
            user_redemptions = [r for r in all_redemptions if r['user_name'].lower() == user_name.lower()]
            ape_redemptions = [r for r in all_redemptions if r['user_name'].lower() == 'americanape'.lower()]
            for r in all_redemptions:
                global_total += int(r['reward']['cost'])
            for r in user_redemptions:
                user_total += int(r['reward']['cost'])
            for r in ape_redemptions:
                ape_total += int(r['reward']['cost'])
            # dprint(user_redemptions)

        print('user total: ', user_total)
        print('ape total: ', ape_total)
        print('global total: ', global_total)

        return {'user': user_total, 'global': global_total - ape_total}





def dprint(d):
    print(json.dumps(d, indent=4))

    


async def main():
    cp = ChannelPoints()
    await cp.get_custom_rewards()
    points = await cp.get_winnable_points('tonistorms')
    print(points)
    # await cp.get_custom_rewards()
    # await cp.create_reward('Set a secret word', 100, 'If someone in chat says your secret word the bot will alert them. After redeeming, whisper Robot_Ape your word.')
    # await cp.create_reward('Spam a message 10 times in chat', 1000, '')
    # await cp.create_reward('Chat history', 50, 'Robot_Ape will say a random message that was said by a user of your choice in the past. If you want your own chat history, just type "me".')
    # await cp.get_winnable_points('AmericanApe')
    # dprint(cp.rewards)
    # return

    # sw_id = cp.rewards['secret word']['id']
    # spam_id = cp.rewards['spam']['id']
    # redemptions = await cp.get_redemptions(sw_id)
    # dprint(redemptions)









if __name__ == '__main__':
    asyncio.run(main())