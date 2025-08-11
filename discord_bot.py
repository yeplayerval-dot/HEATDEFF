import discord
from discord.ext import commands
import requests
import base64
import io
import asyncio
import os
from datetime import datetime

# Configuración del bot
BOT_TOKEN = os.environ.get('DISCORD_BOT_TOKEN')  # Tu token del bot
API_BASE_URL = os.environ.get('API_BASE_URL', 'https://tu-replit-app.replit.app')  # URL de tu app

# Configurar intents
intents = discord.Intents.default()
intents.message_content = True

# Crear bot
bot = commands.Bot(command_prefix='!', intents=intents)

@bot.event
async def on_ready():
    print(f'{bot.user} está conectado a Discord!')
    print(f'API URL: {API_BASE_URL}')

@bot.command(name='gex')
async def gex_command(ctx, ticker: str, date: str = None):
    """
    Obtiene gráfica GEX para un ticker
    Uso: !gex TSLA o !gex TSLA 2025-08-08
    """
    await send_options_chart(ctx, 'gex', ticker, date)

@bot.command(name='dex')
async def dex_command(ctx, ticker: str, date: str = None):
    """
    Obtiene gráfica DEX para un ticker
    Uso: !dex META o !dex META 2025-08-15
    """
    await send_options_chart(ctx, 'dex', ticker, date)

@bot.command(name='dex2')
async def dex2_command(ctx, ticker: str, date: str = None):
    """
    Alias para DEX - Obtiene gráfica DEX para un ticker
    Uso: !dex2 META o !dex2 META 2025-08-15
    """
    await send_options_chart(ctx, 'dex', ticker, date)

@bot.command(name='gev')
async def gev_command(ctx, ticker: str, date: str = None):
    """
    Obtiene gráfica GEV (Gamma * Volume * 100) para un ticker
    Uso: !gev SPY o !gev SPY 2025-08-08
    """
    await send_options_chart(ctx, 'gev', ticker, date)

@bot.command(name='dev')
async def dev_command(ctx, ticker: str, date: str = None):
    """
    Obtiene gráfica DEV (Delta * Volume * 100) para un ticker
    Uso: !dev QQQ o !dev QQQ 2025-08-22
    """
    await send_options_chart(ctx, 'dev', ticker, date)

@bot.command(name='flow')
async def flow_command(ctx, ticker: str, date: str = None):
    """
    Obtiene todas las métricas (GEX, DEX, GEV, DEV) para un ticker
    Uso: !flow TSLA o !flow TSLA 2025-08-08
    """
    await ctx.send(f"📊 Obteniendo todas las métricas para **{ticker.upper()}**...")
    
    metrics = ['gex', 'dex', 'gev', 'dev']
    for metric in metrics:
        await send_options_chart(ctx, metric, ticker, date, show_loading=False)
        await asyncio.sleep(1)  # Pequeña pausa entre envíos

async def send_options_chart(ctx, metric: str, ticker: str, date: str = None, show_loading: bool = True):
    """Función auxiliar para enviar gráficas de opciones"""
    try:
        if show_loading:
            loading_msg = await ctx.send(f"⏳ Obteniendo datos de **{metric.upper()}** para **{ticker.upper()}**...")
        
        # Construir URL de la API
        url = f"{API_BASE_URL}/api/discord/{metric.lower()}/{ticker.upper()}"
        if date:
            url += f"/{date}"
        
        # Hacer petición a la API
        response = requests.get(url, timeout=45)
        data = response.json()
        
        if show_loading:
            await loading_msg.delete()
        
        if data['status'] == 'success':
            # Convertir base64 a imagen
            image_data = base64.b64decode(data['chart_image'])
            image_file = discord.File(io.BytesIO(image_data), filename=f"{ticker}_{metric}.png")
            
            # Crear embed con información
            embed = discord.Embed(
                title=f"{data['ticker']} - {data['metric']} Exposure",
                description=f"📅 **Fecha:** {data['date']}\n💰 **Precio Actual:** ${data['current_price']:.2f}",
                color=get_metric_color(metric),
                timestamp=datetime.now()
            )
            
            # Agregar estadísticas
            summary = data['summary']
            embed.add_field(
                name="📊 Estadísticas",
                value=f"**Strikes:** {summary['total_strikes']}\n**Máximo:** {summary['max_value']:,.0f}\n**Mínimo:** {summary['min_value']:,.0f}",
                inline=True
            )
            
            if summary.get('closest_strike'):
                embed.add_field(
                    name="🎯 Strike Más Cercano",
                    value=f"${summary['closest_strike']:.2f}",
                    inline=True
                )
            
            # Lista de fechas disponibles
            if len(data['available_dates']) > 1:
                dates_str = ', '.join(data['available_dates'][:5])  # Mostrar solo las primeras 5
                if len(data['available_dates']) > 5:
                    dates_str += f" (+{len(data['available_dates']) - 5} más)"
                embed.add_field(
                    name="📅 Fechas Disponibles",
                    value=dates_str,
                    inline=False
                )
            
            embed.set_image(url="attachment://" + f"{ticker}_{metric}.png")
            embed.set_footer(text=f"Solicitado por {ctx.author.display_name}")
            
            await ctx.send(embed=embed, file=image_file)
            
        else:
            # Error en la API
            error_embed = discord.Embed(
                title="❌ Error",
                description=f"**{data['error']}**",
                color=0xff0000
            )
            
            if 'available_dates' in data:
                dates_str = ', '.join(data['available_dates'])
                error_embed.add_field(
                    name="📅 Fechas Disponibles",
                    value=dates_str,
                    inline=False
                )
            
            await ctx.send(embed=error_embed)
            
    except requests.exceptions.Timeout:
        await ctx.send(f"⏰ **Timeout:** La solicitud para {ticker.upper()} tardó demasiado. Intenta de nuevo.")
    except requests.exceptions.RequestException as e:
        await ctx.send(f"🔗 **Error de conexión:** No se pudo conectar a la API. Verifica que esté funcionando.")
    except Exception as e:
        await ctx.send(f"❌ **Error inesperado:** {str(e)}")

def get_metric_color(metric: str) -> int:
    """Obtiene color para el embed según la métrica"""
    colors = {
        'gex': 0x00ff00,  # Verde
        'dex': 0x0099ff,  # Azul
        'gev': 0xffaa00,  # Naranja
        'dev': 0xff00ff   # Magenta
    }
    return colors.get(metric.lower(), 0x808080)

@bot.command(name='help_options', aliases=['ayuda'])
async def help_options(ctx):
    """Muestra ayuda sobre los comandos de opciones"""
    embed = discord.Embed(
        title="📈 Comandos de Options Scraper",
        description="Obtén datos de exposures de opciones en tiempo real",
        color=0x00ff00
    )
    
    embed.add_field(
        name="🔥 Comandos Básicos",
        value="""
        `!gex TICKER` - Gamma Exposure
        `!dex TICKER` - Delta Exposure  
        `!dex2 TICKER` - Delta Exposure (alias)
        `!gev TICKER` - Gamma × Volume × 100
        `!dev TICKER` - Delta × Volume × 100
        """,
        inline=False
    )
    
    embed.add_field(
        name="📅 Con Fecha Específica",
        value="""
        `!gex TSLA 2025-08-08`
        `!dex META 2025-08-15`
        `!gev SPY 2025-08-22`
        """,
        inline=False
    )
    
    embed.add_field(
        name="🚀 Comando Especial",
        value="`!flow TICKER` - Todas las métricas de una vez",
        inline=False
    )
    
    embed.add_field(
        name="📊 Ejemplos",
        value="""
        `!gex TSLA` - GEX para Tesla
        `!dex2 META` - DEX para Meta
        `!flow SPY` - Todas las métricas para SPY
        """,
        inline=False
    )
    
    embed.set_footer(text="El strike más cercano aparece en BLANCO en las gráficas")
    
    await ctx.send(embed=embed)

# Manejo de errores
@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"❌ **Falta el ticker.** Ejemplo: `!gex TSLA` o `!dex META`")
    elif isinstance(error, commands.CommandNotFound):
        pass  # Ignorar comandos no encontrados
    else:
        await ctx.send(f"❌ **Error:** {str(error)}")

if __name__ == '__main__':
    if not BOT_TOKEN:
        print("❌ Error: DISCORD_BOT_TOKEN no está configurado")
        print("Configura tu token en las variables de entorno")
    else:
        print("🚀 Iniciando bot de Discord...")
        bot.run(BOT_TOKEN)