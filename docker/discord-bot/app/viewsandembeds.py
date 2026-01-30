import re
import discord
import logging
import typing
from gatherer import DataGatherer


async def prepare_response(analysis: dict, logger: logging.Logger) -> discord.Embed:
    message_count = analysis.get("message_count") or 0
    time_taken = analysis.get("time_taken") or 0
    model_response = analysis.get("model_response") or {} 

    model_text = model_response.get("response") or ""

    logger.info(model_text)

    description = f"Taken {time_taken:.2f} seconds."

    embed = discord.Embed(
        title="AI Emotion Analysis",
        description=description,
        color=discord.Color.blurple()
    )

    embed.set_footer(text="SIEMAbot v.1.0")
    embed.timestamp = discord.utils.utcnow()

    if message_count == 0:
        description += "\nNo messages were analysed."
        embed.description = description
        return embed

    if len(model_response) == 0:
        description += "\nNo response from the model."
        embed.description = description
        return embed
    
    embed.description = description + f"\nAnalysed {message_count} messages."

    labels = model_response.get("emotion_labels", [])

    if not labels or len(labels) == 0:
        embed.add_field(name="No Labels Found", value="The model did not return any emotion labels.", inline=False)
        return embed

    for label_info in labels:
        label = label_info.get("label") or "Unknown"
        explanation = label_info.get("explanation") or "No explanation provided."
        embed.add_field(name=label, value=explanation, inline=False)

    return embed

    
class ThinkingView(discord.ui.View):
    def __init__(self, analysis_data: dict):
        super().__init__(timeout=None)
        self.analysis_data = analysis_data

    @discord.ui.button(label="Reveal Thinking", style=discord.ButtonStyle.secondary, row=0)
    async def reveal_thinking_callback(self, interaction: discord.Interaction, button: discord.ui.Button):
        full_text = self.analysis_data.get("model_response", {}).get("response", "")
        matches = re.findall(r'<think>(.*?)(?:</think>)', full_text, re.DOTALL)
        
        thinking_content = matches[-1].strip() if matches else "No thinking process found."

        header = "### Chain of Thought:\n"

        chunks = [thinking_content[i:i+1900] for i in range(0, len(thinking_content), 1900)]

        first_chunk = f"{header}{chunks[0]}" if chunks else f"{header}No data available."
        await interaction.response.send_message(content=first_chunk, ephemeral=True)

        if len(chunks) > 1:
            for chunk in chunks[1:]:
                await interaction.followup.send(content=chunk, ephemeral=True)

async def prepare_gather_view(data: dict, gatherer: typing.Optional[DataGatherer], logger: logging.Logger) -> typing.Optional[discord.ui.View]:
    if gatherer is None:
        logger.warning("Data gathering is disabled.")
        return
    
    return FeedbackView(gatherer, data)

class FeedbackView(ThinkingView):
    def __init__(self, gatherer: DataGatherer, analysis_data: dict):
        super().__init__(analysis_data=analysis_data)
        self.gatherer = gatherer

        self.add_item(discord.ui.Button(
            label="Was this analysis helpful?", 
            disabled=True, 
            style=discord.ButtonStyle.gray, 
            row=1
        ))

    async def save_all(self, interaction: discord.Interaction, status: str):
        entry = {
            "timestamp": discord.utils.utcnow().isoformat(),
            "feedback": status,
            "analysis": self.analysis_data 
        }

        filename = f"feedback_{discord.utils.utcnow().strftime('%Y%m%d')}.jsonl"
        await self.gatherer.gather(entry, filename)

    @discord.ui.button(label="Yes", style=discord.ButtonStyle.green, row=2)
    async def yes(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.save_and_respond(interaction, "positive")

    @discord.ui.button(label="No", style=discord.ButtonStyle.red, row=2)
    async def no(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.save_and_respond(interaction, "negative")

    async def save_and_respond(self, interaction: discord.Interaction, sentiment: typing.Literal["positive", "negative"]):
        await self.save_all(interaction, sentiment)
        await self.edit_message(interaction, sentiment)

    async def edit_message(self, interaction: discord.Interaction, sentiment: typing.Literal["positive", "negative"]):
        base_thinking_view = ThinkingView(self.analysis_data)
        colour = discord.Color.green() if sentiment == "positive" else discord.Color.red()
        response_embed = discord.Embed(description="### Thanks for the feedback!", color=colour)
        logging.info(f"User feedback recorded: {sentiment}")
        await interaction.response.edit_message(embeds=[interaction.message.embeds[0], response_embed], view=base_thinking_view) # type: ignore