import discord
from discord.ext import commands
import json

# Lecture du token
with open("config.json", "r") as f:
    config = json.load(f)
TOKEN = config["token"]
GUILD_ID = config["guildId"]

# ID de ton serveur de test Discord
intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix="!", intents=intents)

# Import de la commande
from commands import txttocsv

@bot.event
async def on_ready():
    print(f"Connecté en tant que {bot.user}")
    guild = discord.Object(id=GUILD_ID)
    await txttocsv.setup(bot.tree, guild)
    await bot.tree.sync(guild=guild)
    print("Commandes synchronisées !")

bot.run(TOKEN)