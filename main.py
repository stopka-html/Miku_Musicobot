from __future__ import unicode_literals
import json
import discord
from discord.ext import commands
import keys
import os
import subprocess
import re
from PIL import Image
import requests
import io
TOKEN = keys.TOKEN

list_of_servers = {}


client = commands.Bot(command_prefix = '.', intents = discord.Intents.all())
CHARS = "░▒▓█"  

def image_to_ascii(img, width=35, height=40):
    img = img.resize((width, height))
    pixels = img.load()
    lines = []

    for y in range(height):
        line = []
        for x in range(width):
            r, g, b = pixels[x, y][:3]
            brightness = int((r + g + b) / 3 / 64)  # 0..3
            ch = CHARS[brightness] if brightness > 0 else "█"
            color = f"#{r:02x}{g:02x}{b:02x}" if brightness > 0 else "#000000"
            line.append({"text": ch, "color": color})
        lines.append(line)
    return lines
def send_to_minecraft(lines, ip, rpass):
    for line in lines:
        cmd = 'tellraw @a ' + str(line).replace("'", '"')
        resp =subprocess.run(
            ["mcrcon", "-H", ip , "-p", rpass, cmd],
            capture_output=True)
        if resp.returncode != 0:
            print(resp)
            print(resp.stderr)
            break
        print(resp)

# @client.tree.command(name="minecraftsay")
# async def minecraftsay(interaction: discord.Interaction, text: str):
#     # mcrcon -H 87.167.154.27 -p 12345 "say just checking"
#     os.system('mcrcon -H 87.167.154.27 -p 12345 "say '+text+'"')
#     print(interaction.guild.id)
#     print(list_of_servers[str(interaction.guild.id)]["ip"])
#     result = subprocess.run(
#     [
#         "mcrcon",
#         "-H", list_of_servers[str(interaction.guild.id)]["ip"],
#         "-p", list_of_servers[str(interaction.guild.id)]["rpass"],
#         "\"say" + text+"\""
#     ],
#     capture_output=True,
#     text=True
# )
#     if result.returncode != 0:
#         embed = discord.Embed(title="Error"+result.stderr, color=0xFF0000)
#     else:
#         embed = discord.Embed(title="Message sent", color=0x00FF00)
#     # embed = discord.Embed(title="Message sent", color=0x00FF00)
#     await interaction.response.send_message(embed=embed)

# @client.tree.command(name="minecraftsetup")
# async def minecraftsetup(interaction: discord.Interaction, ip: str, passsw: str, rpass: str):
#     # mcrcon -H 87.167.154.27 -p 12345 "say just checking"
#     list_of_servers[interaction.guild.id] = {"ip": ip, "pass": passsw, "rpass": rpass}
#     with open('server.json', 'w') as f:
#         json.dump(list_of_servers, f)
#     print(list_of_servers)
#     embed = discord.Embed(title="Server added", color=0x00FF00)
#     await interaction.response.send_message(embed=embed ,ephemeral=True)

@client.tree.command(name="ping", description="Перевірка")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message("Pong!", ephemeral=True)

@client.tree.command(name="mcsetname")
async def minesetname(interaction: discord.Interaction, name: str):
    if str(interaction.guild.id) not in list_of_servers:
        await interaction.response.send_message("Server not found", ephemeral=True)
        return
    list_of_servers[str(interaction.guild.id)]["names"][str(interaction.user.id)] = name
    with open('server.json', 'w') as f:
        json.dump(list_of_servers, f)
    print(list_of_servers)
    embed = discord.Embed(title="Name set", color=0x00FF00)
    await interaction.response.send_message(embed=embed ,ephemeral=True)

@client.tree.command(name="mcdeath")
async def mcdeath(interaction: discord.Interaction):
    if str(interaction.guild.id) not in list_of_servers:
        await interaction.response.send_message("Server not found", ephemeral=True)
        return
    if str(interaction.user.id) not in list_of_servers[str(interaction.guild.id)]["names"]:
        await interaction.response.send_message("User not found", ephemeral=True)
        return
    resp = subprocess.run(
        [
            "mcrcon",
            "-H", list_of_servers[str(interaction.guild.id)]["ip"],
            "-p", list_of_servers[str(interaction.guild.id)]["rpass"],
            "data get entity " + list_of_servers[str(interaction.guild.id)]["names"][str(interaction.user.id)] + " LastDeathLocation"
        ],
        capture_output=True
    )
    print(resp)
    if resp.returncode != 0:
        await interaction.response.send_message("Error", ephemeral=True)
        return
    
    clean_output = re.sub(r'\x1b\[[0-9;]*m', '', resp.stdout.decode('utf-8'))
    match = re.search(r'pos: \[I; (-?\d+), (-?\d+), (-?\d+)\]', clean_output)
    if match:
        x, y, z = map(int, match.groups())
        print("Coords:", x, y, z)
    else:
        await interaction.response.send_message("Error, check ur name or smth", ephemeral=True)
        return

    dim_match = re.search(r'dimension: "([^"]+)"', clean_output)
    if dim_match:
        dimension = dim_match.group(1)
        print("Dimension:", dimension)

    # execute in dimension run tp name pos
    tp = subprocess.run(
        [
            "mcrcon",
            "-H", list_of_servers[str(interaction.guild.id)]["ip"],
            "-p", list_of_servers[str(interaction.guild.id)]["rpass"],
            "execute in " + dimension + " run tp " + list_of_servers[str(interaction.guild.id)]["names"][str(interaction.user.id)] + " " + str(x) + " " + str(y) + " " + str(z)
        ],
        capture_output=True
    )
    if tp.returncode != 0:
        await interaction.response.send_message("Error", ephemeral=True)
        return
    embed = discord.Embed(title="Teleported", color=0x00FF00)
    await interaction.response.send_message(embed=embed , ephemeral=True)

@client.tree.command(name="mcchannelsetup")
async def channelsetup(interaction: discord.Interaction, channel: discord.TextChannel):
    list_of_servers[str(interaction.guild.id)].update({"channel": interaction.channel.id})
    with open('server.json', 'w') as f:
        json.dump(list_of_servers, f)
    print(list_of_servers)

@client.event
async def on_message(message: discord.Message):
    # Щоб бот не реагував сам на себе
    if message.author == client.user:
        return
    if str(message.guild.id) in list_of_servers:
        if message.channel.id != list_of_servers[str(message.guild.id)]["channel"]:
            return
        if str(message.author.id) not in list_of_servers[str(message.guild.id)]["names"]:
            list_of_servers[str(message.guild.id)]["names"][str(message.author.id)] = str(message.author)
            return
        print(message.guild.id)
        result = subprocess.run(
    [
        "mcrcon",
        "-H", list_of_servers[str(message.guild.id)]["ip"],
        "-p", list_of_servers[str(message.guild.id)]["rpass"],
        'tellraw @a ["'+list_of_servers[str(message.guild.id)]["names"][str(message.author.id)]+' '+message.content+'"]'
    ],
    capture_output=True
)
        
        if message.attachments:
            for attachment in message.attachments:
                if attachment.filename.lower().endswith(("png", "jpg", "jpeg")):
                    img_bytes = await attachment.read()
                    img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
                    ascii_lines = image_to_ascii(img)
                    send_to_minecraft(ascii_lines, list_of_servers[str(message.guild.id)]["ip"], list_of_servers[str(message.guild.id)]["rpass"])
                    await message.channel.send("✅ Арт відправлено в Minecraft!")

        if result.returncode != 0:
            print(result)
            await message.add_reaction('👎')
        else:
            print(result)
            await message.add_reaction('👍')
        # embed = discord.Embed(title="Message sent", color=0x00FF00)
        
    
    await client.process_commands(message)


def load_servers():
    with open('server.json', 'r') as f:
        global list_of_servers
        try:
            list_of_servers = json.load(f)
        except:
            list_of_servers = {}
load_servers()



@client.command()
async def sync(ctx: commands.Context, guild: discord.Guild = None) -> None:
    if guild is None:
        await client.tree.sync()
        await ctx.send("Синхронізовано команди", ephemeral=True)
    else:
        await client.tree.sync(guild=guild)
        await ctx.send(f"Синхронізовано команди для {guild.name}", ephemeral=True)

@client.event
async def on_ready():
    print("Ready")
    try:
        for guild in client.guilds:
            await client.tree.sync(guild=guild)
            print(f"Синхронізовано команди для {guild.name}")
    except Exception as e:
        print(f"Помилка синхронізації: {e}")
client.run(TOKEN)
