import os
import logging
from flask import Flask, render_template, request, flash, redirect, url_for, make_response, jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from werkzeug.middleware.proxy_fix import ProxyFix
from scraper import OptionScraper
from multi_source_scraper import MultiSourceOptionsScraper
import os
import pandas as pd
from datetime import datetime
from color_schemes import get_professional_color_scheme, get_basic_color_scheme, get_color_legend_professional, get_gev_dev_professional_color_scheme
import traceback
import io
import base64
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend for Discord
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)

# Create the app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-12345")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Configure the database
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///options_data.db")
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}

# Initialize the app with the extension
db.init_app(app)

with app.app_context():
    # Import models
    import models
    db.create_all()

# Add custom Jinja2 filters
@app.template_filter('closest_strike')
def closest_strike_filter(strikes_data, current_price):
    """Find the strike closest to current price"""
    if not current_price or not strikes_data:
        return None
    try:
        strikes = [float(row['Strike']) for row in strikes_data]
        differences = [abs(strike - current_price) for strike in strikes]
        min_diff = min(differences)
        closest_strike = strikes[differences.index(min_diff)]
        return closest_strike
    except:
        return None

@app.template_filter('professional_color')
def professional_color_filter(value):
    """Jinja2 filter for professional color mapping"""
    try:
        bg_color, text_color = get_professional_color_scheme(float(value))
        return bg_color
    except (ValueError, TypeError):
        return '#ffffff'

@app.template_filter('professional_text_color') 
def professional_text_color_filter(value):
    """Jinja2 filter for professional text color"""
    try:
        bg_color, text_color = get_professional_color_scheme(float(value))
        return text_color
    except (ValueError, TypeError):
        return 'black'

@app.template_filter('gev_dev_professional_color')
def gev_dev_professional_color_filter(value):
    """Jinja2 filter for GEV/DEV professional color mapping"""
    try:
        bg_color, text_color = get_gev_dev_professional_color_scheme(float(value))
        return bg_color
    except (ValueError, TypeError):
        return '#ffffff'

@app.template_filter('gev_dev_professional_text_color') 
def gev_dev_professional_text_color_filter(value):
    """Jinja2 filter for GEV/DEV professional text color"""
    try:
        bg_color, text_color = get_gev_dev_professional_color_scheme(float(value))
        return text_color
    except (ValueError, TypeError):
        return 'black'

@app.template_filter('basic_color')
def basic_color_filter(value, metric_type='gex'):
    """Jinja2 filter for basic color mapping"""
    try:
        bg_color, text_color = get_basic_color_scheme(float(value), metric_type)
        return bg_color
    except (ValueError, TypeError):
        return '#ffffff'

@app.template_filter('basic_text_color')
def basic_text_color_filter(value, metric_type='gex'):
    """Jinja2 filter for basic text color"""
    try:
        bg_color, text_color = get_basic_color_scheme(float(value), metric_type)
        return text_color
    except (ValueError, TypeError):
        return 'black'

# Make color legend function available in templates
@app.context_processor
def inject_color_functions():
    return dict(get_color_legend_professional=get_color_legend_professional)

@app.route('/')
def index():
    """Main page with search form"""
    return render_template('index.html')

@app.route('/scrape', methods=['POST'])
def scrape_options():
    """Handle the scraping request"""
    ticker = request.form.get('ticker', '').strip().upper()
    
    if not ticker:
        flash('Por favor ingresa un símbolo de ticker válido', 'error')
        return redirect(url_for('index'))
    
    # Validate ticker format - allow special symbols for indices
    allowed_special = ['SPX', 'SPY', 'QQQ', 'IWM', 'VIX']  # Add more as needed
    if not (ticker.isalpha() and len(ticker) <= 10) and ticker not in allowed_special:
        flash('Formato de ticker inválido. Solo letras, máximo 10 caracteres o símbolos especiales permitidos.', 'error')
        return redirect(url_for('index'))
    
    try:
        logger.info(f"Starting scrape for ticker: {ticker}")
        # Initialize multi-source scraper for multiple calculation versions
        multi_scraper = MultiSourceOptionsScraper()
        
        # Get data from multiple sources with different calculation methods
        options_data = multi_scraper.get_multi_version_data(ticker)
        
        # ARREGLO CRÍTICO: Para SPX, forzar uso del scraper de Yahoo profesional
        if ticker == 'SPX':
            logger.info("SPX detectado - forzando uso del Yahoo scraper profesional con ^SPX")
            from yahoo_options_scraper import YahooOptionsScraper
            yahoo_scraper = YahooOptionsScraper()
            options_data = yahoo_scraper.get_options_data('^SPX')
        
        # Fallback to basic scraper if multi-source fails
        elif not options_data or not options_data.get('combined_exposure_table'):
            logger.warning("Multi-source scraper failed, using basic Yahoo scraper")
            barchart_api_key = os.environ.get('BARCHART_API_KEY')
            basic_scraper = OptionScraper(barchart_api_key=barchart_api_key)
            options_data = basic_scraper.scrape_options_data(ticker)
        
        # Check if we have data - handle new dictionary structure
        has_data = False
        if options_data:
            for key, value in options_data.items():
                if key == 'current_price':
                    continue
                if isinstance(value, dict) and 'data' in value and value['data']:
                    has_data = True
                    break
                elif hasattr(value, 'empty') and not value.empty:
                    has_data = True
                    break
        
        if not has_data:
            flash(f'No se encontraron datos de opciones para {ticker}', 'warning')
            return redirect(url_for('index'))
        
        # Store data in session for results page - optimized
        session_data = {}
        current_price = options_data.get('current_price')
        
        for data_type, df in options_data.items():
            if data_type == 'current_price':
                continue  # Skip storing current_price as it's not a DataFrame
            
            # Handle new dict structure or old DataFrame structure
            if isinstance(df, dict):
                # New structure - already processed
                session_data[data_type] = df
            elif hasattr(df, 'empty') and not df.empty:
                # Old DataFrame structure - convert to dict
                display_df = df.head(100) if len(df) > 100 else df
                session_data[data_type] = {
                    'data': display_df.to_dict('records'),
                    'columns': display_df.columns.tolist(),
                    'total_rows': len(df)
                }
        
        # Store in database
        stored_search = models.OptionsSearch()
        stored_search.ticker = ticker
        stored_search.timestamp = datetime.utcnow()
        stored_search.data_found = len(session_data) > 0
        db.session.add(stored_search)
        db.session.commit()
        
        return render_template('results_fixed.html', 
                             ticker=ticker, 
                             options_data=session_data,
                             current_price=current_price,
                             timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        
    except Exception as e:
        logger.error(f"Error scraping data for {ticker}: {str(e)}")
        logger.error(traceback.format_exc())
        flash(f'Error al obtener datos para {ticker}: {str(e)}', 'error')
        return redirect(url_for('index'))

@app.route('/export/<ticker>')
def export_csv(ticker):
    """Export scraped data to CSV"""
    try:
        # Initialize scraper with Barchart API key if available
        barchart_api_key = os.environ.get('BARCHART_API_KEY')
        scraper = OptionScraper(barchart_api_key=barchart_api_key)
        options_data = scraper.scrape_options_data(ticker)
        
        # Check if we have data for export
        has_export_data = False
        if options_data:
            for key, value in options_data.items():
                if key == 'current_price':
                    continue
                if isinstance(value, dict) and 'data' in value and value['data']:
                    has_export_data = True
                    break
                elif hasattr(value, 'empty') and not value.empty:
                    has_export_data = True
                    break
        
        if not has_export_data:
            flash(f'No hay datos para exportar para {ticker}', 'warning')
            return redirect(url_for('index'))
        
        # Combine all data into one DataFrame - handle new structure
        combined_data = []
        for data_type, df in options_data.items():
            if data_type == 'current_price':
                continue
            
            # Handle new dict structure or old DataFrame structure
            if isinstance(df, dict) and 'data' in df and df['data']:
                # Convert dict data back to DataFrame for export
                import pandas as pd
                temp_df = pd.DataFrame(df['data'])
                temp_df['DataType'] = data_type
                combined_data.append(temp_df)
            elif hasattr(df, 'empty') and not df.empty:
                # Old DataFrame structure
                df_copy = df.copy()
                df_copy['DataType'] = data_type
                combined_data.append(df_copy)
        
        if combined_data:
            final_df = pd.concat(combined_data, ignore_index=True)
            
            # Create CSV response
            output = final_df.to_csv(index=False)
            response = make_response(output)
            response.headers["Content-Disposition"] = f"attachment; filename={ticker}_options_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            response.headers["Content-type"] = "text/csv"
            
            return response
        else:
            flash('No hay datos válidos para exportar', 'warning')
            return redirect(url_for('index'))
            
    except Exception as e:
        logger.error(f"Error exporting CSV for {ticker}: {str(e)}")
        flash(f'Error al exportar datos: {str(e)}', 'error')
        return redirect(url_for('index'))

@app.route('/history')
def search_history():
    """Show search history"""
    try:
        searches = models.OptionsSearch.query.order_by(models.OptionsSearch.timestamp.desc()).limit(50).all()
        return render_template('index.html', recent_searches=searches)
    except Exception as e:
        logger.error(f"Error loading search history: {str(e)}")
        return render_template('index.html')

@app.route('/api/refresh/<ticker>')
def api_refresh_data(ticker):
    """API endpoint for auto-refresh functionality"""
    try:
        ticker = ticker.strip().upper()
        
        # Initialize multi-source scraper for multiple calculation versions
        multi_scraper = MultiSourceOptionsScraper()
        
        # Get data from multiple sources with different calculation methods
        options_data = multi_scraper.get_multi_version_data(ticker)
        
        # Special handling for SPX
        if ticker == 'SPX':
            logger.info("SPX detectado - forzando uso del Yahoo scraper profesional con ^SPX")
            from yahoo_options_scraper import YahooOptionsScraper
            yahoo_scraper = YahooOptionsScraper()
            options_data = yahoo_scraper.get_options_data('^SPX')
        
        # Check if we have data
        has_data = False
        if options_data:
            for key, value in options_data.items():
                if key == 'current_price':
                    continue
                if isinstance(value, dict) and 'data' in value and value['data']:
                    has_data = True
                    break
                elif hasattr(value, 'empty') and not value.empty:
                    has_data = True
                    break
        
        if not has_data:
            return jsonify({'success': False, 'error': f'No se encontraron datos para {ticker}'})
        
        # Convert data to JSON format
        json_data = {}
        current_price = options_data.get('current_price')
        
        for data_type, df in options_data.items():
            if data_type == 'current_price':
                continue
            
            # Handle different data structures
            if isinstance(df, dict):
                json_data[data_type] = df
            elif hasattr(df, 'empty') and not df.empty:
                json_data[data_type] = {
                    'data': df.to_dict('records'),
                    'columns': list(df.columns)
                }
        
        return jsonify({
            'success': True,
            'data': json_data,
            'current_price': current_price,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error refreshing data for {ticker}: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/deployment-info')
def deployment_info():
    """Show deployment information"""
    return render_template('deployment_info.html')

@app.errorhandler(404)
def not_found_error(error):
    return render_template('index.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    logger.error(f"Internal server error: {str(error)}")
    return render_template('index.html'), 500

# ==================== DISCORD BOT API ENDPOINTS ====================

@app.route('/api/discord/<metric>/<ticker>', methods=['GET'])
@app.route('/api/discord/<metric>/<ticker>/<date>', methods=['GET'])
def discord_api(metric, ticker, date=None):
    """
    API endpoint for Discord bot integration
    
    Usage examples:
    - /api/discord/gex/TSLA - Gets GEX data for TSLA (first available date)
    - /api/discord/gex/TSLA/2025-08-08 - Gets GEX data for TSLA on specific date
    - /api/discord/dex/SPY - Gets DEX data for SPY
    - /api/discord/gev/QQQ - Gets GEV data for QQQ  
    - /api/discord/dev/TSLA - Gets DEV data for TSLA
    
    Discord bot commands:
    - !gex TSLA - Gets GEX chart for TSLA
    - !dex2 SPY 2025-08-08 - Gets DEX chart for SPY on specific date
    """
    try:
        ticker = ticker.upper().strip()
        metric = metric.lower().strip()
        
        # Validate metric
        valid_metrics = ['gex', 'dex', 'gev', 'dev']
        if metric not in valid_metrics:
            return jsonify({
                'error': f'Invalid metric. Use one of: {", ".join(valid_metrics)}',
                'status': 'error'
            }), 400
        
        # Validate ticker format
        if not ticker.isalpha() or len(ticker) > 10:
            return jsonify({
                'error': 'Invalid ticker format. Only letters, max 10 characters.',
                'status': 'error'
            }), 400
        
        logger.info(f"Discord API request: {metric.upper()} for {ticker}" + (f" on {date}" if date else ""))
        
        # Get options data
        barchart_api_key = os.environ.get('BARCHART_API_KEY')
        scraper = OptionScraper(barchart_api_key=barchart_api_key)
        options_data = scraper.scrape_options_data(ticker)
        
        if not options_data or 'combined_exposure_table' not in options_data or options_data['combined_exposure_table'].empty:
            return jsonify({
                'error': f'No options data found for {ticker}',
                'status': 'error'
            }), 404
        
        df = options_data['combined_exposure_table']
        current_price = options_data.get('current_price')
        
        # Filter by date if specified
        if date:
            filtered_df = df[df['Expiration'] == date]
            if filtered_df.empty:
                available_dates = sorted(df['Expiration'].unique().tolist())
                return jsonify({
                    'error': f'No data found for {ticker} on {date}',
                    'available_dates': available_dates,
                    'status': 'error'
                }), 404
            df = filtered_df
        else:
            # Use first available date
            first_date = sorted(df['Expiration'].unique())[0]
            df = df[df['Expiration'] == first_date]
            date = first_date
        
        # Generate chart based on metric
        chart_base64 = generate_discord_chart(df, ticker, metric, current_price, date)
        
        # Prepare summary data
        metric_col = f"{metric.upper()}_Combined"
        if metric_col in df.columns:
            try:
                max_val = float(df[metric_col].max()) if not pd.isna(df[metric_col]).all() else 0
                min_val = float(df[metric_col].min()) if not pd.isna(df[metric_col]).all() else 0
            except:
                max_val = 0
                min_val = 0
                
            summary_stats = {
                'total_strikes': len(df),
                'max_value': max_val,
                'min_value': min_val,
                'closest_strike': get_closest_strike(df, current_price) if current_price else None
            }
        else:
            summary_stats = {'error': f'Metric {metric.upper()} not available'}
        
        return jsonify({
            'status': 'success',
            'ticker': ticker,
            'metric': metric.upper(),
            'date': date,
            'current_price': current_price,
            'chart_image': chart_base64,
            'summary': summary_stats,
            'available_dates': sorted(options_data['combined_exposure_table']['Expiration'].unique().tolist())
        })
        
    except Exception as e:
        logger.error(f"Discord API error for {ticker}: {str(e)}")
        logger.error(traceback.format_exc())
        return jsonify({
            'error': f'Internal server error: {str(e)}',
            'status': 'error'
        }), 500

def generate_discord_chart(df, ticker, metric, current_price, date):
    """Generate a chart for Discord bot as base64 encoded image"""
    try:
        plt.style.use('dark_background')
        fig, ax = plt.subplots(figsize=(12, 8))
        
        # Get metric data
        metric_col = f"{metric.upper()}_Combined"
        if metric_col not in df.columns:
            raise ValueError(f"Metric {metric_col} not found in data")
        
        x_data = df['Strike'].astype(float)
        y_data = df[metric_col].fillna(0).astype(float)
        
        # Color mapping based on values
        colors = []
        for val in y_data:
            if metric.upper() in ['GEX', 'GEV']:
                # GEX/GEV color scheme
                if val < -3000:
                    colors.append('#8B00FF')  # Violeta
                elif val < -1000:
                    colors.append('#dc3545')  # Rojo
                elif val < 0:
                    colors.append('#ff8c00')  # Naranja
                elif val <= 1000:
                    colors.append('#ffc107')  # Amarillo
                elif val <= 5000:
                    colors.append('#198754')  # Verde
                else:
                    colors.append('#0d6efd')  # Azul
            else:  # DEX/DEV
                # DEX/DEV color scheme
                if val <= -3000000:
                    colors.append('#8B00FF')  # Violeta
                elif val < -500000:
                    colors.append('#dc3545')  # Rojo
                elif val < 0:
                    colors.append('#ff8c00')  # Naranja
                elif val <= 500000:
                    colors.append('#ffc107')  # Amarillo
                elif val <= 3000000:
                    colors.append('#198754')  # Verde
                else:
                    colors.append('#0d6efd')  # Azul
        
        # Create bar chart
        bars = ax.bar(x_data, y_data, color=colors, alpha=0.8, width=x_data.diff().median()*0.8)
        
        # Highlight closest strike if current_price available
        if current_price:
            closest_strike = get_closest_strike(df, current_price)
            if closest_strike:
                # Find the bar for closest strike and highlight it
                closest_idx = df[df['Strike'] == closest_strike].index
                if len(closest_idx) > 0:
                    bar_idx = list(df.index).index(closest_idx[0])
                    bars[bar_idx].set_edgecolor('white')
                    bars[bar_idx].set_linewidth(3)
        
        # Add current price line
        if current_price:
            ax.axvline(x=current_price, color='white', linestyle='--', linewidth=2, alpha=0.8, label=f'Current: ${current_price:.2f}')
        
        # Formatting
        ax.set_title(f'{ticker} - {metric.upper()} Exposure\n{date}' + (f' (Current: ${current_price:.2f})' if current_price else ''), 
                    fontsize=16, fontweight='bold', color='white')
        ax.set_xlabel('Strike Price ($)', fontsize=12, color='white')
        ax.set_ylabel(f'{metric.upper()} Value', fontsize=12, color='white')
        
        # Format y-axis
        if metric.upper() in ['DEX', 'DEV']:
            ax.yaxis.set_major_formatter(FuncFormatter(lambda x, p: f'{x/1e6:.1f}M' if abs(x) >= 1e6 else f'{x/1e3:.0f}K'))
        else:
            ax.yaxis.set_major_formatter(FuncFormatter(lambda x, p: f'{x/1e3:.0f}K' if abs(x) >= 1e3 else f'{x:.0f}'))
        
        # Grid and styling
        ax.grid(True, alpha=0.3, color='gray')
        ax.tick_params(colors='white')
        
        if current_price:
            ax.legend(loc='upper right')
        
        plt.tight_layout()
        
        # Convert to base64
        buffer = io.BytesIO()
        plt.savefig(buffer, format='png', dpi=150, bbox_inches='tight', facecolor='#1a1a1a')
        buffer.seek(0)
        chart_base64 = base64.b64encode(buffer.getvalue()).decode()
        plt.close(fig)
        
        return chart_base64
        
    except Exception as e:
        logger.error(f"Error generating chart: {str(e)}")
        plt.close('all')  # Clean up any open figures
        raise

def get_closest_strike(df, current_price):
    """Find the strike price closest to current price"""
    if current_price is None:
        return None
    try:
        strikes = df['Strike'].astype(float)
        closest_idx = (strikes - current_price).abs().idxmin()
        return float(df.loc[closest_idx, 'Strike'])
    except:
        return None

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
