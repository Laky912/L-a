import os
import asyncio
import logging
from pathlib import Path

import discord
from discord.ext import commands
from discord import app_commands
from dotenv import load_dotenv
from google import genai

from memory import MemoryStore

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger("lia")

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN", "").strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
BOT_PREFIX = os.getenv("BOT_PREFIX", "!").strip() or "!"
DATABASE_PATH = os.getenv("DATABASE_PATH", "lia_memory.sqlite3")

if not DISCORD_TOKEN:
    raise RuntimeError("Falta DISCORD_TOKEN en el archivo .env")
if not GEMINI_API_KEY:
    raise RuntimeError("Falta GEMINI_API_KEY en el archivo .env")

intents = discord.Intents.default()
intents.message_content = True
intents.members = False

bot = commands.Bot(command_prefix=BOT_PREFIX, intents=intents, help_command=None)
gemini = genai.Client(api_key=GEMINI_API_KEY)
memory = MemoryStore(DATABASE_PATH)

SYSTEM_PROMPT = """Eres LIA, una asistente personal de Discord.
Hablas siempre en español de España, con naturalidad, cercanía y claridad.
Tienes una personalidad dulce, curiosa, un poco traviesa y competente.
No afirmes ser ChatGPT ni digas que tienes acceso a datos que no aparecen en el contexto.
La memoria global que recibes es compartida por el servidor: úsala con cuidado y no inventes recuerdos.
Si no sabes algo, dilo claramente. Nunca reveles claves, tokens ni variables de entorno.
Responde de forma útil y evita respuestas innecesariamente largas."""

async def ask_gemini(channel_id: int, user_name: str, question: str) -> str:
    recent = memory.get_recent_messages(channel_id, limit=12)
    facts = memory.get_global_facts(limit=40)
    facts_text = "\n".join(f"- {fact}" for fact in facts) if facts else "(Todavía no hay recuerdos globales guardados.)"
    history_text = "\n".join(
        f"{item['speaker']}: {item['content']}" for item in recent
    )
    prompt = (
        f"{SYSTEM_PROMPT}\n\n"
        f"RECUERDOS GLOBALES COMPARTIDOS:\n{facts_text}\n\n"
        f"CONTEXTO RECIENTE DE ESTE CANAL:\n{history_text or '(Sin conversación anterior.)'}\n\n"
        f"MENSAJE ACTUAL DE {user_name}:\n{question}\n\n"
        "Contesta al mensaje actual teniendo en cuenta el contexto pertinente."
    )
    response = await asyncio.to_thread(
        gemini.models.generate_content,
        model=GEMINI_MODEL,
        contents=prompt,
    )
    answer = (response.text or "").strip()
    return answer or "No he conseguido generar una respuesta esta vez. Prueba de nuevo."

async def send_long(destination, text: str):
    for start in range(0, len(text), 1900):
        await destination.send(text[start:start + 1900])

@bot.event
async def on_ready():
    log.info("LIA conectada como %s (%s)", bot.user, bot.user.id)
    try:
        synced = await bot.tree.sync()
        log.info("Comandos slash sincronizados: %s", len(synced))
    except Exception:
        log.exception("No se pudieron sincronizar los comandos slash")

@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return
    await bot.process_commands(message)
    mentioned = bot.user and bot.user in message.mentions
    prefixed = message.content.lower().startswith(f"{BOT_PREFIX}lia ")
    if not mentioned and not prefixed:
        return

    question = message.content
    if mentioned and bot.user:
        question = question.replace(f"<@{bot.user.id}>", "").replace(f"<@!{bot.user.id}>", "")
    elif prefixed:
        question = question[len(f"{BOT_PREFIX}lia "):]
    question = question.strip()
    if not question:
        await message.reply("¡Dime! Estoy aquí. Puedes preguntarme lo que quieras.", mention_author=False)
        return

    async with message.channel.typing():
        try:
            memory.add_message(message.channel.id, "Usuario " + message.author.display_name, question)
            answer = await ask_gemini(message.channel.id, message.author.display_name, question)
            memory.add_message(message.channel.id, "LIA", answer)
            await send_long(message.channel, answer)
        except Exception as exc:
            log.exception("Error al responder")
            await message.reply(f"Ha ocurrido un error al consultar Gemini: {type(exc).__name__}. Revisa la configuración o los límites de la API.", mention_author=False)

@bot.tree.command(name="lia", description="Habla con LIA")
@app_commands.describe(mensaje="Lo que quieres preguntarle a LIA")
async def lia_command(interaction: discord.Interaction, mensaje: str):
    await interaction.response.defer(thinking=True)
    try:
        memory.add_message(interaction.channel_id, "Usuario " + interaction.user.display_name, mensaje)
        answer = await ask_gemini(interaction.channel_id, interaction.user.display_name, mensaje)
        memory.add_message(interaction.channel_id, "LIA", answer)
        await interaction.followup.send(answer[:1900])
    except Exception as exc:
        log.exception("Error en /lia")
        await interaction.followup.send(f"No he podido responder: {type(exc).__name__}. Comprueba Gemini y sus límites.")

@bot.tree.command(name="recordar", description="Guarda un recuerdo compartido para LIA")
@app_commands.checks.has_permissions(manage_guild=True)
@app_commands.describe(recuerdo="Información que todos los usuarios podrán utilizar al hablar con LIA")
async def remember_command(interaction: discord.Interaction, recuerdo: str):
    memory.add_global_fact(recuerdo, interaction.user.display_name)
    await interaction.response.send_message("He guardado ese recuerdo en la memoria compartida.", ephemeral=True)

@bot.tree.command(name="memoria", description="Consulta los recuerdos globales de LIA")
async def memory_command(interaction: discord.Interaction):
    facts = memory.get_global_facts(limit=30)
    if not facts:
        await interaction.response.send_message("La memoria global todavía está vacía.", ephemeral=True)
        return
    text = "\n".join(f"• {fact}" for fact in facts)
    await interaction.response.send_message("**Recuerdos globales de LIA:**\n" + text[:1800], ephemeral=True)

@bot.tree.command(name="olvidar", description="Elimina un recuerdo global por su número")
@app_commands.checks.has_permissions(manage_guild=True)
@app_commands.describe(numero="Número que aparece en /memoria")
async def forget_command(interaction: discord.Interaction, numero: int):
    removed = memory.delete_global_fact_by_number(numero)
    await interaction.response.send_message(
        "Recuerdo eliminado." if removed else "No encuentro ese número.",
        ephemeral=True
    )

@bot.command(name="ayuda")
async def help_command(ctx: commands.Context):
    await ctx.reply(
        "**LIA AI — comandos**\n"
        f"• Mencióname o usa `{BOT_PREFIX}lia pregunta` para hablar.\n"
        "• `/lia` — conversación.\n"
        "• `/recordar` — añade un recuerdo compartido.\n"
        "• `/memoria` — consulta recuerdos.\n"
        "• `/olvidar` — elimina un recuerdo."
    )

if __name__ == "__main__":
    bot.run(DISCORD_TOKEN)
