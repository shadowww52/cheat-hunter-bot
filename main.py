import discord
from discord.ext import commands, tasks
from discord.ui import View, Button, Modal, TextInput
import asyncio

# ================= НАСТРОЙКИ =================
TOKEN = "TOKEN"
CATEGORY_ID = 1496029745756766218
LOG_CHANNEL_ID = 1488587294960259264

# ================= СОСТАВ =================
STAFF_CHANNEL_ID = 1481314601923641465

ROLE_PRIORITY = {
    "👑Владелец Проекта": 1482626506156019772,
    "📌 Руководство Проекта": 1481314493190639731,
    "🛠 Технические администраторы": 1481314494201200893,
    "💻 Разработчик": 1482626506156019772,
    "👥 Команда Проекта": 1481314495300108452,
    "♕ Head PR Manager": 1482818293382254622,
    "👑 Главный Администратор": 1481314498811002981,
    "👑 Зам. Главного Администратора": 1481314500497113149,
    "🖥️ Chief Cheat Hunter": 1495353312520835113,
    "🤡 Chief Event Manager": 1495427181596114964,
    "🛠️ Technical Specialist": 101010101010101010,
    "🎥 PR Manager": 1481314502484955137,
    "⭐ Старшие Администраторы": 1481314509095174254,
    "🧑‍💻 PR Assistant": 1481314503630262272,
    "🌐 SMM Specialist": 1495353842345447434,
    "⚙ Администраторы": 1481314509959331995,
    "😈 Старшие Хелперы": 1486911928143052871,
    "🛟 Хелперы": 1481314513008722111,
}

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

ticket_counter = 0

EMOJI_NEW = "<:e:1488763362190954626>"

@tasks.loop(seconds=10)
async def status_task():
    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.watching,
            name="Играет на LAFF DM"
        )
    )

async def send_log(guild, embed):
    channel = guild.get_channel(LOG_CHANNEL_ID)
    if channel:
        await channel.send(embed=embed)

def get_highest_role(member):
    for role_name, role_id in ROLE_PRIORITY.items():
        role = member.guild.get_role(role_id)
        if role in member.roles:
            return role_name
    return None

async def update_staff(guild):
    channel = guild.get_channel(STAFF_CHANNEL_ID)
    if not channel:
        return

    staff_data = {name: [] for name in ROLE_PRIORITY.keys()}

    for member in guild.members:
        role_name = get_highest_role(member)
        if role_name:
            staff_data[role_name].append(member.mention)

    embed = discord.Embed(
        title="📜 Состав проекта",
        color=discord.Color.dark_gray()
    )

    for role_name, members in staff_data.items():
        if members:
            embed.add_field(
                name=role_name,
                value="\n".join(members),
                inline=False
            )

    await channel.purge(limit=5)
    await channel.send(embed=embed)

@bot.event
async def on_member_update(before, after):
    if before.roles != after.roles:
        await update_staff(after.guild)

class ReportModal(Modal, title="Создать жалобу"):

    static_id = TextInput(label="Static ID игрока")
    description = TextInput(label="Опишите нарушение", style=discord.TextStyle.paragraph)
    proof = TextInput(label="Доказательства (ссылка)", required=False)

    async def on_submit(self, interaction: discord.Interaction):
        global ticket_counter
        ticket_counter += 1

        guild = interaction.guild
        author = interaction.user

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            author: discord.PermissionOverwrite(read_messages=True),
            guild.me: discord.PermissionOverwrite(read_messages=True)
        }

        category = guild.get_channel(CATEGORY_ID)

        channel = await guild.create_text_channel(
            name=f"rpt-{ticket_counter}",
            overwrites=overwrites,
            category=category
        )

        embed = discord.Embed(
            title="🌐 CHEAT HUNTERS — LAFF DM",
            description=(
                f"{EMOJI_NEW} Новая жалоба #RPT-{ticket_counter}\n\n"
                f"› Заявитель: {author.mention}\n"
                f"◆ Static ID: {self.static_id}"
            ),
            color=discord.Color.dark_gray()
        )
        embed.set_footer(text=f"by Admin • LAFF DM • #RPT-{ticket_counter}")

        await channel.send(embed=embed, view=TicketView(author, self.static_id))

        log = discord.Embed(
            description=(
                f"{EMOJI_NEW} Новая жалоба #RPT-{ticket_counter}\n"
                f"› Заявитель: {author.mention}\n"
                f"◆ Static ID: {self.static_id}"
            ),
            color=discord.Color.dark_gray()
        )
        log.set_footer(text=f"by Admin • LAFF DM • #RPT-{ticket_counter}")
        await send_log(guild, log)

        await interaction.response.send_message(
            f"Тикет создан: {channel.mention}",
            ephemeral=True
        )

class TicketView(View):
    def __init__(self, author, static_id):
        super().__init__(timeout=None)
        self.author = author
        self.static_id = static_id

    @discord.ui.button(label="📢 Вызван на проверку", style=discord.ButtonStyle.blurple, custom_id="call")
    async def call(self, interaction: discord.Interaction, button: Button):
        await interaction.response.send_message(f"📢 Вызван: {interaction.user.mention}")

    @discord.ui.button(label="🔨 Забанен", style=discord.ButtonStyle.red, custom_id="ban")
    async def ban(self, interaction: discord.Interaction, button: Button):

        await interaction.response.send_message("🔨 Игрок забанен")

        try:
            await self.author.send("🔨 Ваша жалоба одобрена. Игрок забанен.")
        except:
            pass

        log = discord.Embed(
            description=f"✔ ОДОБРЕНА {interaction.user.mention}",
            color=discord.Color.dark_gray()
        )
        log.set_footer(text="by Admin • LAFF DM")
        await send_log(interaction.guild, log)

    @discord.ui.button(label="❌ Не забанен", style=discord.ButtonStyle.gray, custom_id="no_ban")
    async def no_ban(self, interaction: discord.Interaction, button: Button):

        await interaction.response.send_message("❌ Читы не найдены")

        try:
            await self.author.send("❌ Нарушений не найдено по вашей жалобе.")
        except:
            pass

        log = discord.Embed(
            description=f"❌ ЧИТОВ НЕ НАЙДЕНО\nПроверил: {interaction.user.mention}",
            color=discord.Color.dark_gray()
        )
        log.set_footer(text="by Admin • LAFF DM")
        await send_log(interaction.guild, log)

    @discord.ui.button(label="🔒 Закрыть", style=discord.ButtonStyle.secondary, custom_id="close")
    async def close(self, interaction: discord.Interaction, button: Button):

        view = CloseConfirmView()

        await interaction.response.send_message(
            "⏳ Тикет удалится через 5 секунд...\nНажми отмену ниже",
            view=view,
        )

        await asyncio.sleep(5)

        if not view.cancelled:
            await interaction.channel.delete()

class CloseConfirmView(View):
    def __init__(self):
        super().__init__(timeout=5)
        self.cancelled = False

    @discord.ui.button(label="❌ Отмена", style=discord.ButtonStyle.green)
    async def cancel(self, interaction: discord.Interaction, button: Button):
        self.cancelled = True
        await interaction.response.send_message("Закрытие отменено", ephemeral=True)
        self.stop()

class PanelView(View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="📨 Создать жалобу", style=discord.ButtonStyle.primary, custom_id="create")
    async def create(self, interaction: discord.Interaction, button: Button):
        await interaction.response.send_modal(ReportModal())

@bot.command()
async def panel(ctx):

    embed = discord.Embed(
        title="🌐 CHEAT HUNTERS — LAFF DM",
        description=(
            "```"
            "_scan_system: ACTIVE\n"
            "_status: ONLINE\n"
            "_protocol: ANTI-CHEAT v1.0"
            "```\n\n"
            "**СИСТЕМА ЖАЛОБ**\n\n"
            "◆ Создать жалобу — подать жалобу\n\n"
            "› Укажите Static ID игрока\n"
            "› Опишите нарушение\n"
            "› Приложите доказательства\n"
        ),
        color=discord.Color.dark_gray()
    )

    embed.set_image(url="https://cdn.discordapp.com/attachments/1481314616817614911/1496073877187465387/2026-04-21_081852.png")
    embed.set_footer(text="by Admin • LAFF DM")

    await ctx.send(embed=embed, view=PanelView())

@bot.event
async def on_ready():
    print(f"Бот запущен как {bot.user}")

    bot.add_view(PanelView())

    for guild in bot.guilds:
        await update_staff(guild)

    status_task.start()

bot.run(TOKEN)
