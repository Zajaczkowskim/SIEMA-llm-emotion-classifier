import os
import logging
from typing import List
import discord
from discord.components import Button
from discord.ext import commands
import timeit

from gatherer import DataGatherer
from viewsandembeds import prepare_response, prepare_gather_view
from contextmanagers import ContextManager
from llmclient import LLMClient

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger("SIEMAbot")

TOKEN = os.getenv("DISCORD_TOKEN")
MODEL_API_URL = os.getenv("MODEL_API_URL")
MODEL_GENERATE_ENDPOINT = os.getenv("MODEL_GENERATE_ENDPOINT", "/generate")
MODEL_API_CONNECTION_TIMEOUT = int(os.getenv("MODEL_API_CONNECTION_TIMEOUT", '600'))

GATHER_DATA = os.getenv("GATHER_DATA", "False").lower() in ("true", "1", "yes")

REDIS_HOST = os.getenv("REDIS_HOST", "redis_db")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_DB = int(os.getenv("REDIS_DB", "0"))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", None)

class SIEMABot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        intents.messages = True
        intents.message_content = True
        intents.members = True
        
        super().__init__(
            command_prefix=commands.when_mentioned, 
            intents=intents,
            help_command=None 
        )

        self.llm_client = LLMClient(MODEL_API_URL, MODEL_GENERATE_ENDPOINT, MODEL_API_CONNECTION_TIMEOUT) # type: ignore

        self.data_gatherer = None
        if GATHER_DATA:
            gather_path = os.getenv("GATHER_DATA_PATH", "./gathered_data/discord/")
            self.data_gatherer = DataGatherer(gather_path)
            logger.info(f"Data gathering is enabled. Data will be saved to: {gather_path}")

        try:
            logger.info("Setting up Redis context manager...")
            self.context_manager = ContextManager(
                host=REDIS_HOST,
                port=REDIS_PORT,
                db=REDIS_DB,
                password=REDIS_PASSWORD,
                n_messages_in_context=10,
                expire_seconds=3600
            )
            logger.info("Redis context manager setup complete.")
        except Exception as e:
            logger.error(f"Error setting up Redis context manager: {e}", exc_info=True)
            self.context_manager = None


    async def setup_hook(self):
        try:
            synced = await self.tree.sync()
            if synced:
                logger.info(f"Synced {len(synced)} Slash commands.")
            else:
                logger.info("No Slash commands to sync.")
        except Exception as e:
            logger.error(f"Error syncing slash commands: {e}", exc_info=True)

    async def on_ready(self):
        logger.info(f'Logged as {self.user} (ID: {self.user.id})') #type: ignore
        logger.info('Bot is ready!')

    async def on_command_error(self, ctx, error):
        if isinstance(error, commands.CommandNotFound):
            return  
        logger.error(f"An error occurred: {error}", exc_info=True)

main_bot = SIEMABot()

# --- SLASH COMMANDS ---

@main_bot.tree.command(name="ping", description="Check SIEMAbot latency") 
async def ping(interaction: discord.Interaction):
    bot = interaction.client

    if interaction.guild and interaction.guild.name:
        location = f"Server: {interaction.guild.name}"
    elif interaction.context.dm_channel:
        location = "DM"
    else:
        location = "Unknown (Could not determine location)"

    latency_ms = round(bot.latency * 1000)
    
    logger.info(f"{interaction.user} used /ping on: {location}")

    start_time = timeit.default_timer()

    try:
        is_model_up = await bot.llm_client.ping() # type: ignore
        if not is_model_up:
            raise ConnectionRefusedError("Model API is down")
        model_latency = (timeit.default_timer() - start_time) * 1000
        comment = "Model API is reachable."
    except Exception as e:
        logger.error(f"Error pinging model API: {e}", exc_info=True)
        model_latency = -1 
        comment = "Model API is unreachable."
    
    start_time = timeit.default_timer()
    try:
        await bot.context_manager.redis.ping() # type: ignore
        redis_latency = (timeit.default_timer() - start_time) * 1000
        comment_redis = " Redis is reachable."
    except Exception as e:
        logger.error(f"Error pinging Redis: {e}", exc_info=True)
        redis_latency = -1
        comment_redis = " Redis is unreachable."
    
    await interaction.response.send_message(
        f"🏓 **Pong!**\n Bot latency:{latency_ms:.2f} ms\n Model latency:{model_latency:.2f} ms ({comment})\n Redis latency:{redis_latency:.2f} ms ({comment_redis})", 
        ephemeral=True
    )

@main_bot.tree.context_menu(name="SIEMA: Explain Emotions (quick)")
async def explain_emotions(interaction: discord.Interaction, message: discord.Message):
    await interaction.response.defer(ephemeral=True)

    messages_content = []
    target_message_index = None

    try:
        history = [m async for m in message.channel.history(limit=7, before=message)]
        future = [m async for m in message.channel.history(limit=2, after=message)]
        for m in reversed(history): 
            messages_content.append({"sender": m.author.name, "content": m.content})
        target_message_index = len(messages_content)
        messages_content.append({"sender": message.author.name, "content": message.content})
        for m in future:
            messages_content.append({"sender": m.author.name, "content": m.content})
    except discord.Forbidden:
        logger.warning("No permission to read message history. Analyzing only the selected message.")
        messages_content.append({"sender": message.author.name, "content": message.content})
        target_message_index = 0
    except Exception as e:
        logger.error(f"Error fetching message history: {e}", exc_info=True)


    if len(messages_content) == 0:
        response_embed = await prepare_response({"message_count": 0, "time_taken": 0, "model_response": {}}, logger)
        await interaction.followup.send(embed=response_embed, ephemeral=True)
        return
    
    if target_message_index is None: # this edge case is very very unlikely to be run
        messages_content = []
        messages_content.append({"sender": message.author.name, "content": message.content})
        target_message_index = 0
    
    await run_inference_and_respond(interaction, messages_content, target_message_index)

async def run_inference_and_respond(interaction: discord.Interaction, messages: List[str], target_message_index: int):
    bot = interaction.client
    start_time = timeit.default_timer()

    analysis = {}

    try:
        model_response_json = await bot.llm_client.generate_response(messages, target_message_index) # type: ignore
        logger.warning(f"Model response: {model_response_json}")
        stop_time = timeit.default_timer()
        time_taken = stop_time - start_time
        analysis = {
            "model_response": model_response_json,
            "time_taken": time_taken,
            "message_count": len(messages)
        }
        logger.info(f"Model API call took {time_taken:.2f} seconds.")
    except Exception as e:
        logger.error(f"Error calling model API: {e}", exc_info=True)
        stop_time = timeit.default_timer()
        time_taken = stop_time - start_time
        analysis = {
            "model_response": {},
            "time_taken": time_taken,
            "message_count": len(messages)
        }
    finally:
        response = await prepare_response(analysis, logger)
        feedback_view = await prepare_gather_view(analysis, bot.data_gatherer, logger) # type: ignore
        if feedback_view is None:
            await interaction.followup.send(embed=response, ephemeral=True)
            return
        await interaction.followup.send(embed=response, ephemeral=True, view=feedback_view)
        return
        
# -- COMMANDS FOR CUSTOM CONTEXT CREATION ---
@main_bot.tree.context_menu(name="SIEMA: Add Message to Context")
async def add_message_to_context(interaction: discord.Interaction, message: discord.Message):
    bot = interaction.client
    bot_context_manager = bot.context_manager # type: ignore
    if bot_context_manager is None:
        await interaction.response.send_message("Context management is not available.", ephemeral=True)
        return
    message_data = {
        "sender": message.author.name,
        "content": message.content,
        "is_target": False
    }
    await bot_context_manager.add_message_to_context(user_id=interaction.user.id, message_data=message_data)
    await interaction.response.send_message("Message added to your context.", ephemeral=True)

@main_bot.tree.context_menu(name="SIEMA: Add Target to Context")
async def add_target_message_to_context(interaction: discord.Interaction, message: discord.Message):
    bot = interaction.client
    bot_context_manager = bot.context_manager # type: ignore
    if bot_context_manager is None:
        await interaction.response.send_message("Context management is not available.", ephemeral=True)
        return
    message_data = {
        "sender": message.author.name,
        "content": message.content,
        "is_target": True
    }
    try:
        await bot_context_manager.add_message_to_context(user_id=interaction.user.id, message_data=message_data)
    except ValueError as e:
        await interaction.response.send_message(f"Error: {e}", ephemeral=True)
        return
    await interaction.response.send_message("Target message added to your context.", ephemeral=True)

@main_bot.tree.command(name="clear_context", description="Clear your message context")
async def clear_context(interaction: discord.Interaction):
    bot = interaction.client 
    bot_context_manager = bot.context_manager # type: ignore
    if bot_context_manager is None:
        await interaction.response.send_message("Context management is not available.", ephemeral=True)
        return
    await bot_context_manager.clear_context(user_id=interaction.user.id)
    await interaction.response.send_message("Your context has been cleared.", ephemeral=True)

@main_bot.tree.command(name="show_context", description="Show your current message context")
async def show_current_context(interaction: discord.Interaction):
    bot = interaction.client
    bot_context_manager = bot.context_manager # type: ignore
    if bot_context_manager is None:
        await interaction.response.send_message("Context management is not available.", ephemeral=True)
        return
    contexts = await bot_context_manager.get_message_context(user_id=interaction.user.id)
    if not contexts:
        await interaction.response.send_message("Your context is empty.", ephemeral=True)
        return
    context_messages = ""
    for idx, msg in enumerate(contexts):
        role = "Target Message" if msg["is_target"] else f"Message {idx}"
        context_messages += f"**{role}** from *{msg['sender']}*:\n{msg['content']}\n\n"

    await interaction.response.send_message(f"Your current context:\n{context_messages}", ephemeral=True)

@main_bot.tree.command(name="explain_with_context", description="Analyze emotions in the messages added via context menus")
async def explain_emotions_command(interaction: discord.Interaction):
    bot = interaction.client
    bot_context_manager = bot.context_manager # type: ignore
    if bot_context_manager is None:
        response_embed = await prepare_response({"message_count": 0, "time_taken": 0, "model_response": {}}, logger)
        await interaction.followup.send(content="Custom context management turned off. Please change bot setup.", embed=response_embed, ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)

    messages_content = []
    target_message_index = None

    try:
        context_messages = await bot_context_manager.get_message_context(user_id=interaction.user.id)
        for msg in context_messages:
            messages_content.append({"sender": msg["sender"], "content": msg["content"]})
            if msg["is_target"]:
                target_message_index = len(messages_content) - 1
    except Exception as e:
        logger.error(f"Error fetching context messages: {e}", exc_info=True)

    if len(messages_content) == 0:
        response_embed = await prepare_response({"message_count": 0, "time_taken": 0, "model_response": {}}, logger)
        await interaction.followup.send(content="Empty context provided.", embed=response_embed, ephemeral=True)
        return
    
    if target_message_index is None:
        response_embed = await prepare_response({"message_count": 0, "time_taken": 0, "model_response": {}}, logger)
        await interaction.followup.send(content="No target message provided.", embed=response_embed, ephemeral=True)
        return

    await run_inference_and_respond(interaction, messages_content, target_message_index)
# --- RUN ---

if __name__ == "__main__":
    if not TOKEN:
        logger.critical("No token found! Setup DISCORD_TOKEN in environment variables.")
    elif not MODEL_API_URL:
        logger.critical("No model API URL found! Setup MODEL_API_URL in environment variables.")    
    else:
        logging.getLogger('discord').setLevel(logging.WARNING)
        main_bot.run(TOKEN)