"""
discord_bot/bot.py

Runs as its OWN process (separate from the Django web server / `runserver`),
but shares the exact same database by importing Django models directly.
This is the key trick that lets your bot and website never get out of sync.

Run with: python discord_bot/bot.py
(after `pip install discord.py` and setting DISCORD_BOT_TOKEN in your env)
"""
import os
import django

# --- this block MUST run before importing any Django models ---
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "barrel_ledger.settings")
django.setup()
# -----------------------------------------------------------------

import discord
from discord import app_commands

from whiskeys.services import lookup_barrel_code, format_sourcing_reply
from whiskeys.models import WhiskeyProduct
from pricing.models import PriceListing

intents = discord.Intents.default()
client = discord.Client(intents=intents)
tree = app_commands.CommandTree(client)


@tree.command(name="source", description="Look up where an NBC batch/barrel code was sourced")
async def source_command(interaction: discord.Interaction, code: str):
    """Usage in Discord: /source code:1612"""
    rule = lookup_barrel_code(code)
    reply = format_sourcing_reply(rule)
    await interaction.response.send_message(reply)


@tree.command(name="price", description="Check the latest known price for a bottle")
async def price_command(interaction: discord.Interaction, bottle_name: str):
    """Usage in Discord: /price bottle_name:Weller Antique 107"""
    product = (
        WhiskeyProduct.objects
        .filter(name__icontains=bottle_name)
        .first()
    )
    if not product:
        await interaction.response.send_message(f"Couldn't find a bottle matching '{bottle_name}'.")
        return

    listing = (
        PriceListing.objects
        .filter(product=product, in_stock=True)
        .order_by("price")
        .first()
    )
    if not listing:
        await interaction.response.send_message(f"No in-stock listings found for {product}.")
        return

    deal_tag = " 🔥 GOOD DEAL" if listing.is_good_deal else (" ⬇️ NEW LOW" if listing.is_new_low else "")
    await interaction.response.send_message(
        f"**{product}** — ${listing.price} at {listing.retail_source.name}{deal_tag}\n{listing.product_url}"
    )


@client.event
async def on_ready():
    await tree.sync()
    print(f"Bot logged in as {client.user}")


if __name__ == "__main__":
    client.run(os.environ["DISCORD_BOT_TOKEN"])
