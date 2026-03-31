from pymongo import MongoClient
from dotenv import load_dotenv
import os
from flask_socketio import SocketIO

load_dotenv()

mongo_url = os.getenv("MONGO_URl")

client = MongoClient(mongo_url)
db = client["Uber"]
users = db["drivers"]
rides = db["rides"]

socketio = SocketIO(cors_allowed_origins="*")
