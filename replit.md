# Options Data Scraper

## Overview

This is a Flask-based web application that scrapes options data from OptionCharts.io. The application allows users to search for stock ticker symbols and retrieve options trading data including volume, open interest, delta, and gamma values. It features a clean web interface with search functionality, data visualization, and export capabilities.

## User Preferences

Preferred communication style: Simple, everyday language in Spanish.
Interface in Spanish with clear explanations.
Prioritize speed and performance - show only essential "Tabla Combinada de Exposures".
Focus on single comprehensive exposure table with color-coded values for quick analysis.

## System Architecture

### Frontend Architecture
- **Template Engine**: Jinja2 templates with Bootstrap 5 dark theme for responsive UI
- **Styling**: Custom CSS with gradient designs and hover effects
- **JavaScript**: Vanilla JavaScript for form validation, loading states, and user interactions
- **UI Components**: Bootstrap-based navigation, cards, forms, and responsive layout

### Backend Architecture
- **Framework**: Flask with SQLAlchemy ORM for database operations
- **Application Structure**: Modular design with separate files for models, scraping logic, and main application
- **Request Handling**: RESTful routes for search, results display, and data export
- **Error Handling**: Comprehensive logging and user-friendly error messages

### Data Storage
- **Database**: SQLite for development with PostgreSQL support via environment variables
- **ORM**: SQLAlchemy with DeclarativeBase for model definitions
- **Schema**: Two main models - OptionsSearch for search history and OptionsData for scraped results
- **Connection Management**: Pool recycling and pre-ping for connection reliability

### Web Scraping Engine
- **Primary Source**: Yahoo Finance via yfinance library for real-time options data with volume, open interest, and Greeks
- **Expiration Processing**: Optimized to process only 2 nearest expiration dates for improved speed
- **Data Coverage**: Individual strike prices with volume, open interest, delta, gamma, theta, vega
- **Advanced Metrics**: GEX (Gamma Exposure), DEX (Delta Exposure), GEV (Gamma × Volume × 100), DEV (Delta × Volume × 100)
- **Combined Strike Analysis**: Automatic calculation of combined Call + Put metrics by strike price
- **Performance Optimization**: Batch processing and limited data display for faster response times
- **HTTP Client**: yfinance library with built-in session management and error handling
- **Data Processing**: Pandas-based operations with optimized groupby and merge operations for speed

### Data Processing  
- **Export Format**: CSV generation using pandas for data analysis
- **Data Types**: Support for volume, open interest, delta, gamma, theta, vega, GEX, DEX, GEV, DEV metrics
- **Combined Metrics**: Automatic calculation of Call + Put combined values by strike price
- **Interactive Charts**: Chart.js integration for visual analysis of exposure metrics
- **Performance Limits**: Display limited to 100 rows per metric for optimal loading speed
- **Timestamps**: UTC datetime tracking for all searches and data points

## Recent Changes (August 2025)

### Latest Updates - Enhanced Professional Color Scheme & Raw Column Removal (August 7, 2025)
- **Comprehensive 29-Color Gradient**: Implemented professional color scheme with smooth transitions from violet-black (-10M+) to deep blue (100M+) for enhanced visual discrimination
- **Removed Raw Data Columns**: Eliminated "GEX Raw" and "DEX Raw" columns from professional section as requested - now shows only the ITM/OTM adjusted professional calculations
- **Simplified Column Headers**: Updated column headers from "GEX Total" to simply "GEX / DEX / GEV / DEV" for cleaner interface
- **Conditional Color Schemes**: Professional calculations use 29-level gradient while basic calculations maintain original 6-color scheme
- **Method Selector Enhancement**: Added intelligent switching between Basic and Professional color legends based on selected calculation method
- **Data Timing Information**: 
  - **Basic Mode (Yahoo Finance)**: Datos inmediatos durante horario de mercado (tiempo real)
  - **Professional Mode (Black-Scholes)**: Datos inmediatos + 2-3 segundos adicionales para cálculos Black-Scholes
  - **GEV/DEV Professional Color Scheme**: Implementado esquema de 39 colores específico con rangos desde -10M hasta +100B para visualización ultra-granular
  - **Raw Columns Removed**: Eliminadas completamente las columnas "GEX Raw" y "DEX Raw" de la sección profesional
  - **Column Width Optimization**: Reducido ancho de columna "Método" al 10% y aumentado columnas de valores al 55% para mejor visualización de datos
  - **Professional as Default**: Modo profesional ahora aparece primero en selector y se muestra por defecto al buscar cualquier ticker
  - **UI Priority Changes**: Sección profesional priorizada como opción principal, básica como secundaria
  - **Auto-Load Professional Data**: JavaScript mejorado para forzar la carga automática de datos profesionales al cargar la página
  - **Template Order Updated**: Reordenado selector HTML para mostrar opciones profesionales primero con "selected" por defecto

### Previous Updates - Multi-Version Professional Calculator with Heatmap Colors (August 7, 2025)
- **Multi-Source Integration Complete**: Successfully integrated multiple calculation versions with Yahoo Finance, Professional Black-Scholes, and Optionistics scraper
- **Professional Color Heatmap**: Implemented professional color scheme with 29 color gradients from violet-black (-25M) to green-black (+25M) like sns.heatmap/plt.imshow
- **Strike Duplication Fixed**: Eliminated duplicate strikes in professional calculations using drop_duplicates() on Strike+Expiration
- **Default to Basic Interface**: Interface now opens with Basic method selected by default, allowing user to switch to Professional when needed
- **Real-time Color Switching**: Professional strikes display with heatmap colors while Basic strikes use original 6-color scheme
- **Enhanced Data Processing**: 751+ professional strikes calculated with real Black-Scholes methodology using yfinance implied volatility data
- **Calculation Method Badges**: Clear visual indicators showing Basic (blue) vs Professional (green) calculation methods in each row
- **Multiple Data Sources**: Framework ready for Optionistics integration with real Greeks from professional options platforms

### Previous Updates - Professional GEX/DEX Implementation (August 6, 2025)
- **Professional Black-Scholes Integration**: Successfully implemented real professional-grade GEX/DEX calculations using Black-Scholes model
- **Methodology from Industry Leaders**: Based on GexStream, GexBot, and GexScreener professional calculation methods
- **Real Gamma/Delta Calculations**: Now uses implied volatility, time to expiration, and risk-free rates for accurate Greeks
- **Professional GEX Formula**: GEX = Gamma × Open Interest × 100 × (Spot Price)² × 0.01 (industry standard)
- **Professional DEX Formula**: DEX = Delta × Open Interest × 100 × Spot Price (market maker hedging formula)
- **Method Selector Interface**: Working selector allowing users to choose between Basic (Yahoo Finance) and Professional (Black-Scholes) calculations
- **Dual Calculation System**: Both methods now process simultaneously - Basic: ~250 strikes, Professional: ~359 strikes for SPY
- **Strike Ordering Fixed**: Corrected table sorting to display strikes from highest to lowest without gaps
- **Scipy Integration**: Added scipy for normal distribution functions required for Black-Scholes calculations
- **Data Structure Compatibility**: Fixed app.py to handle both DataFrame and dictionary data structures seamlessly
- **Enhanced Accuracy**: Professional calculations provide more comprehensive strike coverage than basic method

### Previous Updates - Performance Optimization & UX Features (August 5, 2025)
- **Persistent Search Bar**: Added search functionality in the navigation bar of results page - no need to return to main page
- **Quick Refresh Button**: Added green refresh button next to search to update same ticker data without navigation
- **Data Update Information**: Clear info panel explaining data refresh frequency and Yahoo Finance data timeliness
- **Market Hours Awareness**: Users informed about market schedule and potential off-hours limitations  
- **Deployment Info Page**: Complete guide for converting to public website via Replit Deployments
- **Performance Optimization**: Removed heavy Chart.js integration to ensure fast page loading
- **Simplified Interface**: Clean, fast-loading tables with color-coded values for immediate analysis
- **Speed Focus**: Prioritized loading speed over visual charts based on user feedback

### Previous Updates - Discord Bot Integration & UI Fixes (August 5, 2025)
- **Discord Bot Complete**: Full Discord bot implementation with commands `!gex`, `!dex`, `!dex2`, `!gev`, `!dev`, `!flow`
- **Discord Bot API**: Complete RESTful API endpoints for Discord integration at `/api/discord/<metric>/<ticker>/<date>`
- **Real-time Chart Generation**: Matplotlib-based chart generation with base64 encoding for Discord bots  
- **Fixed Date Filtering**: Resolved issue where selecting a ticker showed all dates initially - now auto-filters to first date
- **Closest Strike Highlighting**: Strike prices closest to current stock price now display with WHITE background in all tables
- **Enhanced JavaScript**: Improved date filtering logic to work across all four metric tables (GEX, DEX, GEV, DEV)
- **API Response Format**: JSON responses include chart images, summary statistics, and available dates
- **Error Handling**: Comprehensive error responses for invalid tickers, dates, and server errors
- **Chart Styling**: Dark theme charts with color-coded bars matching web interface color schemes
- **Complete Documentation**: Discord bot setup guide in SETUP_DISCORD.md with step-by-step instructions
- **Bot Commands**: Support for `!gex META`, `!dex2 TSLA`, `!flow SPY` and date-specific commands

### Previous Updates - Tabbed Interface & Enhanced Color Schemes
- **Tabbed Interface**: Implemented separate tabs for GEX Total, DEX Total, GEV Total, and DEV Total with Bootstrap navigation
- **Differentiated Color Schemes**: 
  - **GEX/GEV**: Violeta < -3K, Rojo -3K a -1K, Naranja -1K a 0, Amarillo 0 a 1K, Verde 1K a 5K, Azul > 5K
  - **DEX/DEV**: Violeta ≤ -3M, Rojo -3M a -500K, Naranja -500K a 0, Amarillo 0 a 500K, Verde 500K a 3M, Azul ≥ 3M
- **Fixed Color Display**: Removed table-striped class to ensure all value cells display proper background colors
- **Automatic Date Selection**: Eliminated "all dates" option, now defaults to first available date with dropdown for other dates
- **Enhanced CSS**: Added tab styling and fixed table color conflicts for consistent display

### Previous Optimization & Streamlined Interface
- **Advanced Exposure Table**: Comprehensive tables showing GEX, DEX, GEV, DEV combined metrics by strike
- **Corrected Formulas**: GEX = Gamma × OI × 100, DEX = Delta × OI × 100 (fixed from previous incorrect calculations)
- **ITM/OTM Logic**: Proper sign handling for Call/Put combinations based on current stock price
- **Differentiated Processing**: Index tickers (QQQ, SPY, SPX, IWM, NDX) = 5 dates, others = 3 dates
- **Performance Optimization**: Shows only 25 strikes above and 25 below current price for faster loading
- **SPX/NDX Fix**: Proper symbol handling (^SPX, ^NDX) for index options data
- **Current Price Display**: Shows current stock price next to ticker name in title
- **NaN Handling**: Robust validation to prevent template errors with invalid numeric values

## External Dependencies

### Core Framework Dependencies
- **Flask**: Web framework for routing and request handling
- **SQLAlchemy**: Database ORM with migration support
- **Werkzeug**: WSGI utilities including ProxyFix for deployment

### Web Scraping Stack
- **Requests**: HTTP client library for web scraping
- **BeautifulSoup4**: HTML parsing and data extraction
- **Pandas**: Data manipulation and CSV export functionality

### Frontend Libraries
- **Bootstrap 5**: UI framework with dark theme support
- **Bootstrap Icons**: Icon set for enhanced user interface

### Database Support
- **SQLite**: Default database for development and testing
- **PostgreSQL**: Production database support via DATABASE_URL environment variable

### Development Tools
- **Python Logging**: Comprehensive logging system for debugging and monitoring
- **Environment Variables**: Configuration management for secrets and database URLs