# Información de Timing de Datos - Options Scraper

## Delays de Datos por Modo de Cálculo

### Modo Básico (Yahoo Finance)
- **Delay principal**: Inmediato durante horario de mercado (datos en tiempo real)
- **Fuente**: Yahoo Finance API con ecuaciones básicas pre-calculadas
- **Procesamiento adicional**: ~1-2 segundos para calcular GEX/DEX básicos
- **Total**: Inmediato + 1-2 segundos

### Modo Profesional (Black-Scholes)
- **Delay de datos base**: Inmediato (misma fuente que básico)
- **Procesamiento Black-Scholes**: ~2-3 segundos adicionales para cálculos complejos
- **Cálculos profesionales**: Gamma, Delta, implied volatility, time to expiration en tiempo real
- **Total**: Inmediato + 2-3 segundos

## Consideraciones por Horario

### Durante Horario de Mercado (9:30 AM - 4:00 PM EST)
- **Frecuencia de actualización**: Cada 15-20 minutos
- **Recomendación**: Ideal para análisis de tendencias y planificación
- **Uso típico**: Análisis de flujo de opciones, identificación de niveles de soporte/resistencia

### Fuera de Horario de Mercado
- **Datos**: Últimos datos del cierre anterior
- **Actualización**: Mínima hasta apertura siguiente
- **Uso**: Análisis retrospectivo, planificación para próxima sesión

### Pre-market y After-hours
- **Limitaciones**: Datos de opciones no se actualizan en tiempo real
- **Recomendación**: Usar datos del cierre anterior como referencia

## Comparación con Servicios Profesionales

### Datos Gratuitos (Actual)
- Yahoo Finance: 15-20 min delay
- Adecuado para: Análisis medio plazo, educación, backtesting

### Datos Profesionales (Upgrade requerido)
- Bloomberg Terminal: Tiempo real
- Interactive Brokers: Tiempo real con suscripción
- Tradier: ~1-2 segundos de delay
- Costo: $25-100+ USD/mes

## Recomendaciones de Uso

### Para Trading Activo
- Los 15-20 minutos de delay no son adecuados para scalping o trading de alta frecuencia
- Considera upgrade a datos en tiempo real si necesitas trading activo

### Para Análisis de Flujo de Opciones
- El delay actual es perfecto para:
  - Identificar niveles de gamma squeeze
  - Analizar zonas de soporte/resistencia
  - Planificar entradas y salidas a mediano plazo
  - Educación y aprendizaje de patrones

### Horarios Óptimos para Usar la Aplicación
- **9:45 AM - 10:00 AM EST**: Datos post-apertura disponibles
- **12:00 PM - 1:00 PM EST**: Datos de medio día
- **3:45 PM - 4:15 PM EST**: Datos pre-cierre y cierre
- **4:15 PM - 5:00 PM EST**: Datos finales del día

## Próximas Mejoras Planificadas
- Integración con APIs de datos en tiempo real (opcional)
- Indicadores de frescura de datos en la interfaz
- Alertas automáticas cuando los datos se actualicen
- Soporte para múltiples zonas horarias