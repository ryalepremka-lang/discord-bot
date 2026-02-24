import discord
from discord.ext import commands, tasks
from discord import app_commands
import json
import os

TOKEN = os.getenv("TOKEN")

GUILD_ID = 1475118901779238923
KANAL_ID = 1475142157814857738
ROLA_EVENT = "Raid"            # rola do sprawdzania
ROLA_UPRAWNIONA = "Organizator"  # tylko ta rola może używać komend

EMOJI_YES = "✅"
EMOJI_NO = "❌"

PLIK = "event.json"

intents = discord.Intents.default()
intents.members = True
intents.reactions = True
intents.guilds = True

bot = commands.Bot(command_prefix="!", intents=intents)


# ====== FUNKCJE POMOCNICZE ======

def zapisz_event(message_id):
    with open(PLIK, "w") as f:
        json.dump({"message_id": message_id}, f)

def wczytaj_event():
    if not os.path.exists(PLIK):
        return None
    with open(PLIK, "r") as f:
        data = json.load(f)
        return data.get("message_id")

def usun_event():
    if os.path.exists(PLIK):
        os.remove(PLIK)


# ====== READY ======
@bot.event
async def on_ready():
    await bot.tree.sync(guild=discord.Object(id=GUILD_ID))
    print(f"Zalogowano jako {bot.user}")

    if wczytaj_event() and not remind_loop.is_running():
        remind_loop.start()


# ====== /ogloszenia ======
@bot.tree.command(name="ogloszenia", description="Tworzy ogłoszenie", guild=discord.Object(id=GUILD_ID))
@app_commands.describe(tresc="Treść ogłoszenia")
async def ogloszenia(interaction: discord.Interaction, tresc: str):

    # sprawdzanie roli
    if not any(role.name == ROLA_UPRAWNIONA for role in interaction.user.roles):
        await interaction.response.send_message("Brak uprawnień.", ephemeral=True)
        return

    if interaction.channel.id != KANAL_ID:
        await interaction.response.send_message("Ta komenda działa tylko na wyznaczonym kanale.", ephemeral=True)
        return

    message = await interaction.channel.send(tresc)
    await message.add_reaction(EMOJI_YES)
    await message.add_reaction(EMOJI_NO)

    zapisz_event(message.id)

    if not remind_loop.is_running():
        remind_loop.start()

    await interaction.response.send_message("Ogłoszenie utworzone!", ephemeral=True)


# ====== /stop ======
@bot.tree.command(name="stop", description="Zatrzymuje przypomnienia", guild=discord.Object(id=GUILD_ID))
async def stop(interaction: discord.Interaction):

    if not any(role.name == ROLA_UPRAWNIONA for role in interaction.user.roles):
        await interaction.response.send_message("Brak uprawnień.", ephemeral=True)
        return

    remind_loop.stop()
    usun_event()

    await interaction.response.send_message("Przypomnienia zatrzymane.", ephemeral=True)


# ====== PĘTLA CO 3 GODZINY ======
@tasks.loop(hours=3)
async def remind_loop():

    message_id = wczytaj_event()
    if not message_id:
        return

    guild = bot.get_guild(GUILD_ID)
    channel = guild.get_channel(KANAL_ID)

    try:
        message = await channel.fetch_message(message_id)
    except:
        return

    reacted_users = set()

    for reaction in message.reactions:
        if str(reaction.emoji) in [EMOJI_YES, EMOJI_NO]:
            async for user in reaction.users():
                reacted_users.add(user.id)

    role = discord.utils.get(guild.roles, name=ROLA_EVENT)
    if role is None:
        return

    not_reacted = [
        member.mention
        for member in role.members
        if not member.bot and member.id not in reacted_users
    ]

    if not_reacted:
        await channel.send("Przypomnienie! Brak reakcji od:\n" + " ".join(not_reacted))


bot.run(TOKEN)