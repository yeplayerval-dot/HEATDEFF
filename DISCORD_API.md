# Discord Bot API Integration

## Overview

This Options Scraper now includes a RESTful API specifically designed for Discord bot integration. You can create commands in your Discord bot that will fetch options data and generate charts.

## API Endpoints

### Main Endpoint
```
GET /api/discord/<metric>/<ticker>
GET /api/discord/<metric>/<ticker>/<date>
```

### Supported Metrics
- `gex` - Gamma Exposure
- `dex` - Delta Exposure  
- `gev` - Gamma * Volume * 100
- `dev` - Delta * Volume * 100

### Examples

**Basic Usage (uses first available date):**
```
GET /api/discord/gex/TSLA
GET /api/discord/dex/SPY
GET /api/discord/gev/QQQ
GET /api/discord/dev/META
```

**With Specific Date:**
```
GET /api/discord/gex/TSLA/2025-08-08
GET /api/discord/dex/SPY/2025-08-15
```

## Response Format

```json
{
  "status": "success",
  "ticker": "TSLA",
  "metric": "GEX",
  "date": "2025-08-08",
  "current_price": 309.26,
  "chart_image": "base64_encoded_png_image",
  "summary": {
    "total_strikes": 50,
    "max_value": 5432.1,
    "min_value": -2341.8,
    "closest_strike": 310.0
  },
  "available_dates": ["2025-08-08", "2025-08-15", "2025-08-22"]
}
```

## Discord Bot Implementation

### Sample Discord.py Bot Code

```python
import discord
from discord.ext import commands
import requests
import base64
import io

# Your bot configuration
BOT_TOKEN = 'your_discord_bot_token'
API_BASE_URL = 'https://your-replit-app.replit.app/api/discord'

bot = commands.Bot(command_prefix='!', intents=discord.Intents.default())

@bot.command(name='gex')
async def gex_command(ctx, ticker: str, date: str = None):
    """Get GEX exposure chart for a ticker"""
    try:
        url = f"{API_BASE_URL}/gex/{ticker.upper()}"
        if date:
            url += f"/{date}"
        
        response = requests.get(url, timeout=30)
        data = response.json()
        
        if data['status'] == 'success':
            # Convert base64 to image
            image_data = base64.b64decode(data['chart_image'])
            image_file = discord.File(io.BytesIO(image_data), filename=f"{ticker}_gex.png")
            
            # Create embed
            embed = discord.Embed(
                title=f"{data['ticker']} - {data['metric']} Exposure",
                description=f"Date: {data['date']}\nCurrent Price: ${data['current_price']:.2f}",
                color=0x00ff00
            )
            embed.add_field(name="Total Strikes", value=data['summary']['total_strikes'], inline=True)
            embed.add_field(name="Max Value", value=f"{data['summary']['max_value']:,.0f}", inline=True) 
            embed.add_field(name="Min Value", value=f"{data['summary']['min_value']:,.0f}", inline=True)
            
            if data['summary']['closest_strike']:
                embed.add_field(name="Closest Strike", value=f"${data['summary']['closest_strike']:.2f}", inline=True)
            
            embed.set_image(url="attachment://" + f"{ticker}_gex.png")
            
            await ctx.send(embed=embed, file=image_file)
        else:
            await ctx.send(f"❌ Error: {data['error']}")
            
    except Exception as e:
        await ctx.send(f"❌ Error fetching data: {str(e)}")

@bot.command(name='dex')
async def dex_command(ctx, ticker: str, date: str = None):
    """Get DEX exposure chart for a ticker"""
    # Similar implementation as gex_command but with 'dex' endpoint

@bot.command(name='gev')
async def gev_command(ctx, ticker: str, date: str = None):
    """Get GEV exposure chart for a ticker"""
    # Similar implementation as gex_command but with 'gev' endpoint

@bot.command(name='dev')
async def dev_command(ctx, ticker: str, date: str = None):
    """Get DEV exposure chart for a ticker"""
    # Similar implementation as gex_command but with 'dev' endpoint

bot.run(BOT_TOKEN)
```

### Command Usage in Discord

```
!gex TSLA              # Get GEX chart for TSLA (first available date)
!gex TSLA 2025-08-08   # Get GEX chart for TSLA on specific date
!dex SPY               # Get DEX chart for SPY
!gev QQQ 2025-08-15    # Get GEV chart for QQQ on specific date
!dev META              # Get DEV chart for META
```

## Chart Features

- **Color-coded bars** based on exposure values
- **White border highlight** on strike closest to current price
- **Current price line** (white dashed line)
- **Dark theme** optimized for Discord
- **High resolution** (150 DPI) for clarity
- **Proper scaling** (K/M formatting for large numbers)

## Error Handling

The API returns proper HTTP status codes and error messages:

- `400` - Invalid metric or ticker format
- `404` - No data found for ticker/date
- `500` - Internal server error

Error response format:
```json
{
  "error": "No options data found for INVALID",
  "status": "error"
}
```

## Rate Limiting

Consider implementing rate limiting in your Discord bot to avoid overwhelming the API. The scraping process can take 5-15 seconds depending on the ticker.

## Notes

- Charts are generated in real-time with fresh data
- Base64 images are typically 200-500KB
- API supports all major stock tickers with options
- Index tickers (SPY, QQQ, IWM) process 5 expiration dates
- Regular stocks process 3 expiration dates