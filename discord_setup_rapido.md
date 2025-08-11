# Configuración Rápida del Bot de Discord - Options Scraper

## 🚀 Pasos Rápidos (5 minutos)

### 1. Crear Bot en Discord
1. Ve a https://discord.com/developers/applications
2. Clic en **"New Application"** → Dale nombre: "Options Bot"
3. Ir a **"Bot"** (menú lateral) 
4. Clic **"Add Bot"**
5. **COPIA EL TOKEN** (lo necesitas después)

### 2. Invitar Bot a tu Servidor
1. En **"OAuth2" > "URL Generator"**
2. Selecciona: ☑️ `bot`
3. Permisos: ☑️ Send Messages, ☑️ Embed Links, ☑️ Attach Files
4. **Copia la URL generada** e invita el bot a tu servidor

### 3. Configurar en Replit
En tu proyecto, ve a **Secrets** (🔒) y agrega:

```
DISCORD_BOT_TOKEN=tu_token_copiado_aqui
API_BASE_URL=https://tu-replit-app.replit.app
```

### 4. Ejecutar Bot
En una nueva terminal o pestaña:
```bash
python discord_bot.py
```

¡Listo! Ya puedes usar los comandos.

## 📱 Comandos Disponibles

### Básicos
- `!gex META` - Gamma Exposure para Meta
- `!dex TSLA` - Delta Exposure para Tesla  
- `!dex2 SPY` - Delta Exposure para SPY (alias de dex)
- `!gev QQQ` - Gamma × Volume × 100 para QQQ
- `!dev AAPL` - Delta × Volume × 100 para Apple

### Con Fecha Específica
- `!gex TSLA 2025-08-08` - GEX para Tesla en fecha específica
- `!dex META 2025-08-15` - DEX para Meta en fecha específica

### Comando Completo
- `!flow TSLA` - **Envía TODAS las métricas** (GEX, DEX, GEV, DEV) de una vez

### Ayuda
- `!help_options` - Muestra todos los comandos

## 🎯 Ejemplos de Uso Real

```
!gex TSLA          → Gráfica GEX para Tesla
!dex2 META         → Gráfica DEX para Meta  
!flow SPY          → TODAS las métricas para SPY
!gev QQQ           → Gamma×Volume para QQQ
!dev AAPL          → Delta×Volume para Apple
!gex TSLA 2025-08-08 → GEX específico por fecha
```

## ✅ Funcionamiento

- **Gráficas en tiempo real** con datos frescos
- **Strike más cercano en BLANCO** resaltado
- **Respuestas en 5-15 segundos** según el ticker
- **Todos los tickers** con opciones funcionan
- **Manejo de errores** automático

## 🔧 Solución de Problemas

**Bot no responde:**
- Revisa que el token esté bien copiado en Secrets
- Verifica que el bot tenga permisos en el canal

**Error de API:**
- Confirma que tu app de Replit esté corriendo
- Verifica la URL en API_BASE_URL

**Datos tardan:**
- Es normal, algunos tickers tardan 5-15 segundos
- El bot tiene timeout de 45 segundos

## 🎨 Características

✅ Gráficas con colores consistentes (Violeta, Rojo, Naranja, Amarillo, Verde, Azul)
✅ Strike más cercano destacado en BLANCO
✅ Estadísticas detalladas en cada respuesta  
✅ Fechas disponibles mostradas en errores
✅ Soporte para índices (SPY, QQQ) y acciones individuales
✅ Comando `!flow` para análisis completo

Ya tienes todo configurado. Solo necesitas el token de Discord y ejecutar `python discord_bot.py` 🚀