
import asyncio
import json
import websockets
import aiohttp


class TwitchWS:

    def __init__(self, client_id, token, subscriptions, event_callback):
        self.client_id = client_id
        self.token = token
        self.subscriptions = subscriptions
        self.event_callback = event_callback

    async def connect(self):
        async with websockets.connect(
            "wss://eventsub.wss.twitch.tv/ws"
        ) as ws:

            print("WebSocket connected")

            async for message in ws:
                try:
                    data = json.loads(message)

                    message_type = data["metadata"]["message_type"]
                    subscription_type = data["metadata"].get("subscription_type")

                    if message_type == "session_welcome":
                        session_id = data["payload"]["session"]["id"]

                        print("Session ID:", session_id)

                        for subscription in self.subscriptions:
                            try:
                                await self.subscribe(session_id, subscription)
                            except Exception as error:
                                print("Subscription failed:", error)

                    elif message_type == "notification":
                        event = data["payload"]["event"]
                        await self.event_callback(event, subscription_type)

                    elif message_type == "session_keepalive":
                        pass

                    elif message_type == "session_reconnect":
                        reconnect_url = data["payload"]["session"]["reconnect_url"]
                        print("Reconnect requested:", reconnect_url)

                    elif message_type == "revocation":
                        print("Subscription revoked:", data["payload"])

                except Exception as error:
                    print("WebSocket message error:", error)

    async def subscribe(self, session_id, subscription):

        subscription["transport"] = {
            "method": "websocket",
            "session_id": session_id
        }

        headers = {
            "Client-Id": self.client_id,
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://api.twitch.tv/helix/eventsub/subscriptions",
                headers=headers,
                json=subscription
            ) as response:

                result = await response.json()

                if response.status >= 400:
                    raise Exception(json.dumps(result))

                print("\nSubscription created:")
                print(result['data'][0]['type'])
