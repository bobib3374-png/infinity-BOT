import discord
from discord.ext import commands
from discord import app_commands
import datetime

class TicketsCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.tickets = {}  # Store ticket data: {channel_id: ticket_info}

    @app_commands.command(name="tickets", description="Create a new support ticket in the current channel")
    @app_commands.describe(
        subject="The subject of your ticket",
        description="A detailed description of your issue"
    )
    async def create_ticket(
        self, 
        interaction: discord.Interaction,
        subject: str,
        description: str
    ):
        """Create a new ticket in the current channel"""
        
        # Create an embed for the ticket
        embed = discord.Embed(
            title=f"🎫 Ticket: {subject}",
            description=description,
            color=discord.Color.blue(),
            timestamp=datetime.datetime.now()
        )
        
        embed.add_field(
            name="Created by",
            value=interaction.user.mention,
            inline=True
        )
        
        embed.add_field(
            name="Status",
            value="🟢 Open",
            inline=True
        )
        
        embed.add_field(
            name="Ticket ID",
            value=f"#{len(self.tickets) + 1}",
            inline=True
        )
        
        embed.set_footer(text=f"User ID: {interaction.user.id}")
        
        # Create a view with action buttons
        view = TicketView(self.bot, interaction.user.id)
        
        # Send the ticket to the channel
        message = await interaction.channel.send(embed=embed, view=view)
        
        # Store ticket information
        self.tickets[message.id] = {
            "user_id": interaction.user.id,
            "subject": subject,
            "description": description,
            "status": "open",
            "created_at": datetime.datetime.now(),
            "channel_id": interaction.channel.id
        }
        
        # Respond to the interaction
        await interaction.response.send_message(
            f"✅ Ticket created! View it here: {message.jump_url}",
            ephemeral=True
        )

    @app_commands.command(name="ticket_close", description="Close a ticket (ticket owner or staff only)")
    @app_commands.describe(ticket_id="The message ID of the ticket to close")
    async def close_ticket(self, interaction: discord.Interaction, ticket_id: str):
        """Close a ticket"""
        try:
            ticket_msg_id = int(ticket_id)
        except ValueError:
            await interaction.response.send_message("❌ Invalid ticket ID format", ephemeral=True)
            return
        
        if ticket_msg_id not in self.tickets:
            await interaction.response.send_message("❌ Ticket not found", ephemeral=True)
            return
        
        ticket = self.tickets[ticket_msg_id]
        
        # Check if user is the ticket creator or has admin permissions
        if interaction.user.id != ticket["user_id"] and not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ You can only close your own tickets", ephemeral=True)
            return
        
        # Update ticket status
        ticket["status"] = "closed"
        
        # Try to update the original message
        try:
            channel = interaction.guild.get_channel(ticket["channel_id"])
            if channel:
                msg = await channel.fetch_message(ticket_msg_id)
                embed = msg.embeds[0]
                embed.colour = discord.Color.red()
                
                # Update status field
                for i, field in enumerate(embed.fields):
                    if field.name == "Status":
                        embed.set_field_at(i, name="Status", value="🔴 Closed", inline=True)
                
                await msg.edit(embed=embed)
        except:
            pass
        
        await interaction.response.send_message("✅ Ticket closed!", ephemeral=True)


class TicketView(discord.ui.View):
    def __init__(self, bot, ticket_creator_id):
        super().__init__()
        self.bot = bot
        self.ticket_creator_id = ticket_creator_id

    @discord.ui.button(label="🎫 Open", style=discord.ButtonStyle.green, custom_id="ticket_open")
    async def open_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(
            f"ℹ️ This ticket was created by {interaction.message.embeds[0].footer.text}",
            ephemeral=True
        )

    @discord.ui.button(label="✏️ Edit", style=discord.ButtonStyle.gray, custom_id="ticket_edit")
    async def edit_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.ticket_creator_id and not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Only the ticket creator can edit", ephemeral=True)
            return
        
        await interaction.response.send_message(
            "📝 Edit functionality - you can use `/ticket_close` to close this ticket",
            ephemeral=True
        )

    @discord.ui.button(label="🔒 Close", style=discord.ButtonStyle.red, custom_id="ticket_close")
    async def close_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.ticket_creator_id and not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Only the ticket creator or admins can close", ephemeral=True)
            return
        
        embed = interaction.message.embeds[0]
        embed.colour = discord.Color.red()
        
        # Update status field
        for i, field in enumerate(embed.fields):
            if field.name == "Status":
                embed.set_field_at(i, name="Status", value="🔴 Closed", inline=True)
        
        await interaction.message.edit(embed=embed, view=None)
        await interaction.response.send_message("✅ Ticket closed!", ephemeral=True)


async def setup(bot):
    await bot.add_cog(TicketsCog(bot))
