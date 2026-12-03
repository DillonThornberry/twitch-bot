from os import getenv
from pymongo import MongoClient
import json
import re
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()


class DB:

    def __init__(self):
        mongo_client = MongoClient(getenv('MONGO_URI'))
        db = mongo_client['twitch_chatbot']
        self.collection = db['main']

    def get_awaiting_flag(self, twitch_username):
        data = self.collection.find_one({})
        is_awaiting = data.get('users', {}).get(twitch_username, {}).get('is_awaiting', False) if data else False
        return is_awaiting

    def get_words_found(self, twitch_username):
        data = self.collection.find_one({})
        words_found = data.get('users', {}).get(twitch_username, {}).get('words_found', 0) if data else 0
        return words_found

    def get_all_words(self):
        data = self.collection.find_one({})
        return data.get('secretWords', {})


    def add_secret_word(self, word, twitch_username, timestamp=datetime.now()):
        wordObj = {'word': word, 'setBy': twitch_username, 'timestamp': timestamp}
        self.collection.update_one(
            {},
            {
                '$push': {
                    'secretWords': wordObj
                }
            }
        )
        return

    def delete_secret_word(self, word):
        self.collection.update_one(
            {},
            {
                '$pull': {
                    'secretWords': {'word': word}
                }
            }
        )

    def update_user_flag(self, twitch_username, is_awaiting):
        result = self.collection.update_one(
            {},
            {
                '$set': {
                    f'users.{twitch_username}.is_awaiting': is_awaiting
                }
            },
            upsert=True
        )
        print(result)

    def increment_words_found(self, twitch_username):
        result = self.collection.update_one(
            {},
            {
                '$inc': {
                    f'users.{twitch_username}.words_found': 1
                }
            },
            upsert=True
        )
        print(result)


    def store_chat_message(self, twitch_username, message, timestamp):
        result = self.collection.update_one(
            {},
            {
                '$push': {
                    'chatHistory': {'twitch_username': twitch_username, 'message': message, 'timestamp': timestamp}
                }
            }
        )
        return True

    def get_chat_history(self):
        history = self.collection.find_one()['chatHistory']
        return history


if __name__ == '__main__':
    db = DB()

    #print(db.get_all_words())
    print('db main is firing')
    # print(db.get_words_found('AmericanApe'))

    #db.incrementWordsFound('AmericanApe')
    # db.updateUserFlag('AmericanApe', True)

    # with open('secretworddata.json', 'r') as file:
    #     data = json.load(file)

    #     for username in data:
    #         wordObjs = data[username]['secretWords']
    #         for wordObj in wordObjs:
    #             db.addSecretWord(wordObj['word'], username, datetime.fromtimestamp(wordObj['timestamp'] / 1000))
            
    

        
    # def set(self, key, value):
    #     data = {}

    #     if self.filename.exists():
    #         with open(self.filename, "r") as file:
    #             data = json.load(file)

    #     data[key] = value

    #     with open(self.filename, "w") as file:
    #         json.dump(data, file, indent=4)
