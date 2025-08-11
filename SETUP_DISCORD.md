# Configuración del Bot de Discord para Options Scraper

## Paso 1: Crear el Bot en Discord

1. Ve al [Discord Developer Portal](https://discord.com/developers/applications)
2. Haz clic en **"New Application"**
3. Dale un nombre (ej: "Options Scraper Bot")
4. Ve a la sección **"Bot"** en el menú lateral
5. Haz clic en **"Add Bot"**
6. En **"Token"**, copia el token (lo necesitarás después)

## Paso 2: Configurar Permisos

En la sección **"Bot"**, habilita:
- [x] Send Messages
- [x] Embed Links
- [x] Attach Files
- [x] Use Slash Commands (opcional)

En **"OAuth2" > "URL Generator"**:
- **Scopes:** Selecciona `bot`
- **Bot Permissions:** 
  - Send Messages
  - Embed Links  
  - Attach Files

Copia la URL generada y úsala para invitar el bot a tu servidor.

## Paso 3: Configurar Variables de Entorno en Replit

En tu proyecto de Replit, ve a **Secrets** (el ícono de candado) y agrega:

```
DISCORD_BOT_TOKEN=tu_token_aqui
API_BASE_URL=https://tu-replit-app.replit.app
```

## Paso 4: Instalar Dependencias

Añade `discord.py` a tu proyecto:

```bash
pip install discord.py
```

O agrega en tu `requirements.txt`:
```
discord.py>=2.3.0
```

## Paso 5: Ejecutar el Bot

Ejecuta el archivo `discord_bot.py`:

```bash
python discord_bot.py
```

## Comandos Disponibles

### Comandos Básicos
- `!gex TICKER` - Gamma Exposure para cualquier ticker
- `!dex TICKER` - Delta Exposure para cualquier ticker  
- `!dex2 TICKER` - Alias para DEX
- `!gev TICKER` - Gamma × Volume × 100
- `!dev TICKER` - Delta × Volume × 100

### Comandos con Fecha
- `!gex TSLA 2025-08-08` - GEX para Tesla en fecha específica
- `!dex META 2025-08-15` - DEX para Meta en fecha específica

### Comando Completo
- `!flow TICKER` - Envía todas las métricas (GEX, DEX, GEV, DEV) de una vez

### Ejemplos de Uso
```
!gex TSLA
!dex META  
!dex2 SPY
!gev QQQ
!dev AAPL
!flow TSLA
!gex TSLA 2025-08-08
!help_options
```

## Características del Bot

✅ **Gráficas en tiempo real** con datos frescos de Yahoo Finance
✅ **Strike más cercano resaltado** en blanco en todas las gráficas
✅ **Colores consistentes** con la interfaz web
✅ **Manejo de errores** completo con mensajes informativos
✅ **Múltiples fechas** con selector automático de la más cercana
✅ **Estadísticas detalladas** en cada respuesta
✅ **Soporte para todos los tickers** con opciones

## Solución de Problemas

### El bot no responde
- Verifica que el `DISCORD_BOT_TOKEN` esté configurado correctamente
- Asegúrate de que el bot tenga permisos en el canal
- Revisa que la `API_BASE_URL` apunte a tu app de Replit

### Error de API
- Confirma que tu app de Replit esté ejecutándose
- Verifica que la URL en `API_BASE_URL` sea correcta
- Los datos pueden tardar 5-15 segundos en procesarse

### Timeout
- Algunos tickers pueden tardar más en procesarse
- El bot tiene un timeout de 45 segundos por seguridad

## Arquitectura

```
Discord Bot (discord_bot.py)
    ↓ HTTP Request
Replit App (/api/discord/<metric>/<ticker>/<date>)
    ↓ Data Processing  
Yahoo Finance API (yfinance)
    ↓ Chart Generation
Matplotlib + Base64 → Discord
```

## Personalización

Puedes modificar:
- **Colores de embeds** en `get_metric_color()`
- **Timeouts** en las requests HTTP
- **Prefijo de comandos** cambiando `command_prefix='!'`
- **Mensajes de ayuda** en `help_options()`

## Consejos de Uso

1. **Usa `!flow TICKER`** para obtener una vista completa
2. **El comando `!help_options`** muestra todos los comandos disponibles
3. **Los strikes más cercanos** aparecen en blanco en las gráficas
4. **Fechas automáticas:** Si no especificas fecha, usa la más cercana
5. **Tickers soportados:** Cualquier ticker con opciones (TSLA, META, SPY, QQQ, AAPL, etc.)