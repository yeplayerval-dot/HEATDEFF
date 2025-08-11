import requests
import pandas as pd
import logging
from typing import Dict, List, Optional
import json
from datetime import datetime
import time
import yfinance as yf
from professional_gex_calculator import ProfessionalGEXCalculator

logger = logging.getLogger(__name__)

class YahooOptionsScraper:
    """Scraper for Yahoo Finance options data with real volume, open interest, and Greeks by strike price"""
    
    def __init__(self):
        self.base_url = "https://query1.finance.yahoo.com"
        self.session = requests.Session()
        self.professional_calculator = ProfessionalGEXCalculator()
        
        # Set headers to mimic browser requests
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'application/json,text/plain,*/*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Referer': 'https://finance.yahoo.com/',
        })
    
    def get_options_data(self, symbol: str) -> Dict[str, pd.DataFrame]:
        """
        Get real options data from Yahoo Finance using yfinance library with multiple expiration dates
        
        Args:
            symbol: Stock ticker symbol (e.g., 'TSLA', 'AAPL')
            max_weekly: Maximum number of weekly expirations to fetch (default: 4)
            max_intraday: Maximum number of intraday/daily expirations to fetch (default: 5)
            
        Returns:
            Dictionary with volume, open_interest, delta, gamma DataFrames by strike price and expiration
        """
        results = {
            'volume': pd.DataFrame(),
            'open_interest': pd.DataFrame(), 
            'delta': pd.DataFrame(),
            'gamma': pd.DataFrame(),
            'theta': pd.DataFrame(),
            'vega': pd.DataFrame(),
            'implied_volatility': pd.DataFrame(),
            'gex': pd.DataFrame(),  # Gamma Exposure
            'dex': pd.DataFrame(),  # Delta Exposure  
            'gev': pd.DataFrame(),  # Gamma * Volume * 100
            'dev': pd.DataFrame(),  # Delta * Volume * 100
            'combined_strike_volume': pd.DataFrame(),  # Combined volume per strike
            'combined_strike_oi': pd.DataFrame()       # Combined OI per strike
        }
        
        try:
            logger.info(f"Fetching real options data from Yahoo Finance for {symbol}")
            
            # Create ticker object
            ticker = yf.Ticker(symbol)
            
            # Get available expiration dates
            try:
                expiry_dates = ticker.options
                if not expiry_dates:
                    logger.warning(f"No options expiration dates found for {symbol}")
                    return results
                
                logger.info(f"Found {len(expiry_dates)} expiration dates for {symbol}")
                
                # ARREGLO CRÍTICO: Determinar cuántas fechas procesar según el ticker
                # Para SPX usar ^SPX, para NDX usar ^NDX - FORZAR CONVERSIÓN ANTES DE BUSCAR OPCIONES
                corrected_symbol = symbol
                if symbol.upper() == 'SPX':
                    corrected_symbol = '^SPX'
                    # CRÍTICO: Actualizar el ticker object INMEDIATAMENTE
                    ticker = yf.Ticker('^SPX')
                    expiry_dates = ticker.options  # Recargar fechas con símbolo correcto
                    logger.info(f"SPX convertido a ^SPX - Fechas encontradas: {len(expiry_dates)}")
                elif symbol.upper() == 'NDX':
                    corrected_symbol = '^NDX'
                    # CRÍTICO: Actualizar el ticker object INMEDIATAMENTE  
                    ticker = yf.Ticker('^NDX')
                    expiry_dates = ticker.options  # Recargar fechas con símbolo correcto
                    logger.info(f"NDX convertido a ^NDX - Fechas encontradas: {len(expiry_dates)}")
                
                index_tickers = ['QQQ', 'SPY', '^SPX', 'SPX', 'IWM', '^NDX', 'NDX']
                is_index_ticker = (symbol.upper() in [t.replace('^', '') for t in index_tickers] or 
                                 corrected_symbol in index_tickers)
                if is_index_ticker:
                    # Para índices: 5 días consecutivos
                    limited_expiries = expiry_dates[:5]
                    logger.info(f"Processing {len(limited_expiries)} expiry dates for index ticker {symbol} (using {corrected_symbol})")
                    
                    # Ya manejamos la conversión arriba, solo ajustar las fechas limitadas
                    if not expiry_dates:
                        logger.warning(f"No expiry dates found for {corrected_symbol}")
                        return results
                else:
                    # Para otros tickers: semana actual + 2 siguientes (aproximadamente 3 fechas)
                    limited_expiries = expiry_dates[:3]
                    logger.info(f"Processing {len(limited_expiries)} expiry dates for regular ticker {symbol}")
                
                # Obtener precio actual de la acción
                try:
                    current_price = ticker.history(period="1d")['Close'].iloc[-1]
                    logger.info(f"Current price for {symbol}: ${current_price:.2f}")
                except:
                    current_price = None
                    logger.warning(f"Could not get current price for {symbol}")
                
                # Process each expiration date
                for expiry in limited_expiries:
                    try:
                        logger.info(f"Processing expiration: {expiry}")
                        options_chain = ticker.option_chain(expiry)
                        
                        # Process calls
                        if hasattr(options_chain, 'calls') and not options_chain.calls.empty:
                            self._process_yfinance_data(options_chain.calls, 'Call', symbol, expiry, results, current_price)
                        
                        # Process puts
                        if hasattr(options_chain, 'puts') and not options_chain.puts.empty:
                            self._process_yfinance_data(options_chain.puts, 'Put', symbol, expiry, results, current_price)
                            
                    except Exception as e:
                        logger.warning(f"Error processing expiry {expiry}: {str(e)}")
                        continue
                
                # Store current price in results for later use
                results['current_price'] = current_price
                
                # Calcular métricas solo si hay datos suficientes
                if not results['volume'].empty and not results['open_interest'].empty:
                    self._calculate_combined_strike_metrics(results)
                    
                    # Solo calcular exposures si hay gamma y delta
                    if not results['gamma'].empty and not results['delta'].empty:
                        self._calculate_exposure_metrics(results)
                        self._calculate_combined_strike_exposures(results)
                        # Calcular métricas combinadas por strike con signos correctos
                        self._calculate_combined_exposure_table(results, current_price)
                    else:
                        # Si no hay gamma/delta, crear tabla vacía para evitar errores de template
                        logger.warning("No gamma/delta data available, creating empty combined exposure table")
                        results['combined_exposure_table'] = pd.DataFrame({
                            'Strike': [],
                            'Expiration': [],
                            'GEX_Combined': [],
                            'DEX_Combined': [],
                            'GEV_Combined': [],
                            'DEV_Combined': []
                        })
                else:
                    # Si no hay volume/open interest, crear tabla vacía
                    logger.warning("No volume/open interest data available, creating empty combined exposure table")
                    results['combined_exposure_table'] = pd.DataFrame({
                        'Strike': [],
                        'Expiration': [],
                        'GEX_Combined': [],
                        'DEX_Combined': [],
                        'GEV_Combined': [],
                        'DEV_Combined': []
                    })
                
                total_contracts = len(results['volume']) + len(results['open_interest'])
                if total_contracts > 0:
                    logger.info(f"Successfully extracted {total_contracts} option contracts from Yahoo Finance for {symbol}")
                else:
                    logger.warning(f"No option contracts with data found for {symbol}")
                
            except Exception as e:
                logger.error(f"Error accessing options for {symbol}: {str(e)}")
                return results
            
        except Exception as e:
            logger.error(f"Error fetching Yahoo options data for {symbol}: {str(e)}")
            
        return results
    
    def _process_yfinance_data(self, options_df: pd.DataFrame, option_type: str, symbol: str, expiry: str, results: Dict[str, pd.DataFrame], current_price: Optional[float] = None):
        """Process calls or puts DataFrame from yfinance - optimized version"""
        
        # Almacenar datos crudos para el calculador profesional
        if not hasattr(self, '_raw_options_data'):
            self._raw_options_data = {}
        if expiry not in self._raw_options_data:
            self._raw_options_data[expiry] = {'calls': pd.DataFrame(), 'puts': pd.DataFrame()}
        
        # Guardar los datos originales de yfinance
        if option_type == 'Call':
            self._raw_options_data[expiry]['calls'] = options_df.copy()
        else:
            self._raw_options_data[expiry]['puts'] = options_df.copy()
        
        # Procesar en lotes para mayor eficiencia
        data_rows = {
            'volume': [],
            'open_interest': [],
            'implied_volatility': [],
            'delta': [],
            'gamma': [],
            'theta': [],
            'vega': []
        }
        
        for _, row in options_df.iterrows():
            try:
                strike = row.get('strike', 0)
                if pd.isna(strike) or strike == 0:
                    continue
                    
                option_label = f"{option_type} Strike {strike} Exp {expiry}"
                
                # Volume - arreglo para manejar NaN y valores faltantes
                volume = row.get('volume', 0)
                # Convertir NaN a 0 y manejar tipos adecuadamente
                if pd.isna(volume) or volume is None:
                    volume = 0
                else:
                    try:
                        volume = float(volume)
                    except (ValueError, TypeError):
                        volume = 0
                
                if volume >= 0:  # Cambio: permitir volumen 0 para mostrar datos completos
                    data_rows['volume'].append({
                        'Metric': f'{option_label} Volume',
                        'Value': int(volume),
                        'Strike': strike,
                        'Option_Type': option_type,
                        'Expiration': expiry,
                        'Source': 'Yahoo Finance'
                    })
                
                # Open Interest - arreglo para manejar NaN y valores faltantes
                open_interest = row.get('openInterest', 0)
                # Convertir NaN a 0 y manejar tipos adecuadamente
                if pd.isna(open_interest) or open_interest is None:
                    open_interest = 0
                else:
                    try:
                        open_interest = float(open_interest)
                    except (ValueError, TypeError):
                        open_interest = 0
                
                if open_interest >= 0:  # Cambio: permitir OI=0 para mostrar datos completos
                    data_rows['open_interest'].append({
                        'Metric': f'{option_label} Open Interest',
                        'Value': int(open_interest),
                        'Strike': strike,
                        'Option_Type': option_type,
                        'Expiration': expiry,
                        'Source': 'Yahoo Finance'
                    })
                
                # Calcular Greeks - arreglo para manejar más casos y datos faltantes
                option_last_price = row.get('lastPrice', 0)
                implied_vol = row.get('impliedVolatility', 0)
                
                # ARREGLO CRÍTICO: Obtener precio actual del subyacente, no del option
                if not hasattr(self, '_underlying_price') or not self._underlying_price:
                    try:
                        import yfinance as yf
                        ticker_obj = yf.Ticker(symbol)
                        hist = ticker_obj.history(period="1d")
                        if not hist.empty:
                            self._underlying_price = float(hist['Close'].iloc[-1])
                        else:
                            # Fallback: usar info
                            info = ticker_obj.info
                            self._underlying_price = info.get('currentPrice', info.get('regularMarketPrice', 637))  # 637 aprox SPY actual
                    except:
                        self._underlying_price = 637 if symbol == 'SPY' else 515 if symbol == 'QQQ' else strike
                        
                current_price = self._underlying_price
                
                # Manejar valores NaN y None para IV
                if pd.isna(implied_vol) or implied_vol is None:
                    implied_vol = 0.2  # Usar IV por defecto del 20%
                
                # Calcular Greeks incluso si volumen es 0 pero tenemos IV válida
                if implied_vol > 0 and current_price >= 0:
                        
                        greeks = self._estimate_greeks(float(strike), float(current_price), float(implied_vol), option_type)
                        
                        for greek_name, greek_value in greeks.items():
                            if greek_value is not None:
                                data_rows[greek_name].append({
                                    'Metric': f'{option_label} {greek_name.title()}',
                                    'Value': greek_value,
                                    'Strike': strike,
                                    'Option_Type': option_type,
                                    'Expiration': expiry,
                                    'Volume': int(volume),
                                    'Open_Interest': int(open_interest),
                                    'Current_Price': current_price,
                                    'Source': 'Calculated'
                                })
                
            except Exception as e:
                logger.warning(f"Error processing option data: {str(e)}")
                continue
        
        # Agregar todos los datos en lotes
        for data_type, rows in data_rows.items():
            if rows:
                new_df = pd.DataFrame(rows)
                results[data_type] = pd.concat([results[data_type], new_df], ignore_index=True)
    
    def _estimate_greeks(self, strike: float, current_price: float, implied_vol: float, option_type: str) -> Dict[str, Optional[float]]:
        """
        ARREGLO CRÍTICO: Calcular Greeks usando Black-Scholes real en lugar de aproximaciones
        """
        try:
            from scipy.stats import norm
            import numpy as np
            
            # ARREGLO: Verificar y corregir IV anómala de Yahoo Finance
            if implied_vol < 0.01:  # Si IV < 1%, usar IV histórica típica
                if strike and current_price:
                    # IV típica basada en moneyness para SPY/QQQ
                    moneyness = current_price / strike
                    if 0.95 <= moneyness <= 1.05:  # ATM
                        implied_vol = 0.15  # 15% típico ATM
                    elif moneyness < 0.95:  # OTM calls / ITM puts
                        implied_vol = 0.20  # 20% típico OTM
                    else:  # ITM calls / OTM puts
                        implied_vol = 0.18  # 18% típico ITM
                else:
                    implied_vol = 0.15  # Default 15%
                    
                logger.warning(f"IV anómala corregida para Strike {strike}: IV_original < 1%, usando IV={implied_vol:.1%}")
            
            # Parámetros Black-Scholes
            S = current_price  # Precio actual
            K = strike         # Strike price
            T = 7/365         # 7 días por defecto (típico para análisis)
            r = 0.05          # Tasa libre de riesgo 5%
            sigma = implied_vol
            
            # Verificar parámetros válidos
            if S <= 0 or K <= 0 or T <= 0 or sigma <= 0:
                logger.warning(f"Parámetros inválidos: S={S}, K={K}, T={T}, sigma={sigma}")
                return {'delta': None, 'gamma': None, 'theta': None, 'vega': None}
            
            # Calcular d1 y d2
            d1 = (np.log(S/K) + (r + 0.5*sigma**2)*T) / (sigma*np.sqrt(T))
            d2 = d1 - sigma*np.sqrt(T)
            
            # Calcular Greeks con Black-Scholes REAL
            if option_type == 'Call':
                delta = float(norm.cdf(d1))
            else:  # Put
                delta = float(norm.cdf(d1) - 1)
            
            # Gamma es igual para calls y puts
            gamma = float(norm.pdf(d1) / (S * sigma * np.sqrt(T)))
            
            # Theta (time decay)
            if option_type == 'Call':
                theta = float(-(S * norm.pdf(d1) * sigma) / (2 * np.sqrt(T)) - r * K * np.exp(-r * T) * norm.cdf(d2)) / 365
            else:  # Put
                theta = float(-(S * norm.pdf(d1) * sigma) / (2 * np.sqrt(T)) + r * K * np.exp(-r * T) * norm.cdf(-d2)) / 365
            
            # Vega (sensitivity to volatility)
            vega = float(S * norm.pdf(d1) * np.sqrt(T) / 100)  # Divided by 100 for 1% change
            
            # Log para debugging strikes ATM con IV corregida
            if abs(S - K) <= 10:
                logger.info(f"Greeks calculados para Strike {K}: Gamma={gamma:.6f}, Delta={delta:.6f}, IV_used={sigma:.1%}")
            
            return {
                'delta': delta,  # Sin redondeo para mantener precisión completa
                'gamma': gamma,  # Sin redondeo para mantener precisión completa
                'theta': theta,  # Sin redondeo para mantener precisión completa
                'vega': vega     # Sin redondeo para mantener precisión completa
            }
            
        except Exception as e:
            logger.error(f"Error calculating Greeks: {str(e)}")
            return {
                'delta': None,
                'gamma': None,
                'theta': None,
                'vega': None
            }
    
    def _classify_expiration_dates(self, expiry_dates: List[str]) -> tuple:
        """
        Classify expiration dates into weekly and intraday/daily categories
        
        Args:
            expiry_dates: List of expiration date strings
            
        Returns:
            Tuple of (weekly_expiries, intraday_expiries)
        """
        from datetime import datetime, timedelta
        
        weekly_expiries = []
        intraday_expiries = []
        
        current_date = datetime.now().date()
        
        for expiry_str in expiry_dates:
            try:
                expiry_date = datetime.strptime(expiry_str, '%Y-%m-%d').date()
                days_to_expiry = (expiry_date - current_date).days
                
                # Classify based on days to expiry and day of week
                # Weekly options typically expire on Fridays
                # Intraday/daily options are very close (0-3 days)
                if days_to_expiry <= 3:
                    intraday_expiries.append(expiry_str)
                elif expiry_date.weekday() == 4:  # Friday = 4
                    weekly_expiries.append(expiry_str)
                elif days_to_expiry <= 10:  # Close expiry, likely daily
                    intraday_expiries.append(expiry_str)
                else:
                    weekly_expiries.append(expiry_str)
                    
            except Exception as e:
                logger.warning(f"Error parsing expiry date {expiry_str}: {str(e)}")
                # Default to weekly if can't parse
                weekly_expiries.append(expiry_str)
        
        return weekly_expiries, intraday_expiries
    
    def _calculate_combined_strike_metrics(self, results: Dict[str, pd.DataFrame]):
        """Calculate combined volume and open interest by strike price - optimized"""
        try:
            # Combined Volume by Strike - versión más rápida
            if not results['volume'].empty:
                combined_volume = results['volume'].groupby(['Strike', 'Expiration'], as_index=False)['Value'].sum()
                combined_volume['Metric'] = combined_volume.apply(
                    lambda x: f"Strike {x['Strike']} Combined Volume (Exp {x['Expiration']})", axis=1
                )
                combined_volume['Source'] = 'Call + Put Combined'
                results['combined_strike_volume'] = combined_volume[['Metric', 'Value', 'Strike', 'Expiration', 'Source']]
            
            # Combined Open Interest by Strike - versión más rápida
            if not results['open_interest'].empty:
                combined_oi = results['open_interest'].groupby(['Strike', 'Expiration'], as_index=False)['Value'].sum()
                combined_oi['Metric'] = combined_oi.apply(
                    lambda x: f"Strike {x['Strike']} Combined OI (Exp {x['Expiration']})", axis=1
                )
                combined_oi['Source'] = 'Call + Put Combined'
                results['combined_strike_oi'] = combined_oi[['Metric', 'Value', 'Strike', 'Expiration', 'Source']]
                    
        except Exception as e:
            logger.error(f"Error calculating combined strike metrics: {str(e)}")
    
    def _calculate_exposure_metrics(self, results: Dict[str, pd.DataFrame]):
        """Calculate GEX, DEX, GEV, DEV metrics - optimized version"""
        try:
            # Simplificar cálculos usando merge en lugar de bucles
            if not results['gamma'].empty and not results['delta'].empty and not results['volume'].empty:
                # Merge gamma, delta y volume en un solo DataFrame
                base_df = results['gamma'].merge(
                    results['delta'], 
                    on=['Strike', 'Expiration', 'Option_Type'], 
                    suffixes=('_gamma', '_delta')
                ).merge(
                    results['volume'], 
                    on=['Strike', 'Expiration', 'Option_Type']
                )
                
                if not base_df.empty:
                    # Merge con open interest para las fórmulas correctas
                    base_df = base_df.merge(
                        results['open_interest'], 
                        on=['Strike', 'Expiration', 'Option_Type'],
                        suffixes=('', '_oi')
                    )
                    
                    # INVESTIGACIÓN: Logging para detectar problema específico con Gamma
                    base_df['GEX'] = base_df['Value_gamma'] * base_df['Value_oi'] * 100  # Gamma × OI × 100
                    base_df['DEX'] = base_df['Value_delta'] * base_df['Value_oi'] * 100  # Delta × OI × 100
                    base_df['GEV'] = base_df['Value_gamma'] * base_df['Value'] * 100     # Gamma × Volume × 100
                    base_df['DEV'] = base_df['Value_delta'] * base_df['Value'] * 100     # Delta × Volume × 100
                    
                    # DETECCIÓN: Logging específico para identificar el problema
                    problematic_rows = base_df[(base_df['GEX'] == 0) & (base_df['DEX'] != 0) & (base_df['Strike'].between(620, 650))]
                    if not problematic_rows.empty:
                        for idx, row in problematic_rows.iterrows():
                            logger.error(f"YAHOO SCRAPER - Strike {row['Strike']}: GEX=0 (gamma={row['Value_gamma']:.8f}, OI={row['Value_oi']}) pero DEX={row['DEX']:.2f} (delta={row['Value_delta']:.8f})")
                    
                    problematic_gev = base_df[(base_df['GEV'] == 0) & (base_df['DEV'] != 0) & (base_df['Strike'].between(620, 650))]
                    if not problematic_gev.empty:
                        for idx, row in problematic_gev.iterrows():
                            logger.error(f"YAHOO SCRAPER - Strike {row['Strike']}: GEV=0 (gamma={row['Value_gamma']:.8f}, vol={row['Value']}) pero DEV={row['DEV']:.2f} (delta={row['Value_delta']:.8f})")
                    
                    # Crear DataFrames de resultado
                    for metric in ['GEX', 'DEX', 'GEV', 'DEV']:
                        metric_df = base_df[['Strike', 'Expiration', 'Option_Type', metric]].copy()
                        metric_df['Value'] = metric_df[metric]
                        metric_df['Metric'] = metric_df.apply(
                            lambda x: f"{x['Option_Type']} Strike {x['Strike']} Exp {x['Expiration']} {metric}", axis=1
                        )
                        metric_df['Source'] = f'Calculated {metric}'
                        
                        results[metric.lower()] = metric_df[['Metric', 'Value', 'Strike', 'Option_Type', 'Expiration', 'Source']]
                
        except Exception as e:
            logger.error(f"Error calculating exposure metrics: {str(e)}")
            
    def _calculate_combined_strike_exposures(self, results: Dict[str, pd.DataFrame]):
        """Calculate combined GEX and DEX by strike (PUT + CALL) - optimized"""
        try:
            # GEX combinado
            if not results['gex'].empty:
                gex_combined = results['gex'].groupby(['Strike', 'Expiration'], as_index=False)['Value'].sum()
                gex_combined['Metric'] = gex_combined.apply(
                    lambda x: f"Strike {x['Strike']} Combined GEX (Exp {x['Expiration']})", axis=1
                )
                gex_combined['Option_Type'] = 'Combined'
                gex_combined['Source'] = 'Call + Put Combined'
                results['gex'] = pd.concat([results['gex'], gex_combined], ignore_index=True)
            
            # DEX combinado
            if not results['dex'].empty:
                dex_combined = results['dex'].groupby(['Strike', 'Expiration'], as_index=False)['Value'].sum()
                dex_combined['Metric'] = dex_combined.apply(
                    lambda x: f"Strike {x['Strike']} Combined DEX (Exp {x['Expiration']})", axis=1
                )
                dex_combined['Option_Type'] = 'Combined'
                dex_combined['Source'] = 'Call + Put Combined'
                results['dex'] = pd.concat([results['dex'], dex_combined], ignore_index=True)
                
        except Exception as e:
            logger.error(f"Error calculating combined strike exposures: {str(e)}")
    
    def _calculate_combined_exposure_table(self, results: Dict[str, pd.DataFrame], current_price: Optional[float]):
        """Calculate combined exposure table by strike using PROFESSIONAL methodology"""
        try:
            # Nuevo: Intentar calcular usando metodología profesional de Black-Scholes
            try:
                # Preparar datos para el calculador profesional
                options_data_for_professional = {}
                
                # Buscar datos de calls y puts por expiry
                expiries = set()
                if 'volume' in results and not results['volume'].empty:
                    expiries.update(results['volume']['Expiration'].unique())
                if 'open_interest' in results and not results['open_interest'].empty:
                    expiries.update(results['open_interest']['Expiration'].unique())
                
                for expiry in expiries:
                    # Crear diccionarios para consolidar datos por strike
                    calls_by_strike = {}
                    puts_by_strike = {}
                    
                    # Extraer calls consolidando por strike
                    for key in ['volume', 'open_interest', 'implied_volatility']:
                        if key in results and not results[key].empty:
                            calls_df = results[key][
                                (results[key]['Expiration'] == expiry) & 
                                (results[key]['Option_Type'] == 'Call')
                            ]
                            for _, row in calls_df.iterrows():
                                strike = row['Strike']
                                if strike not in calls_by_strike:
                                    calls_by_strike[strike] = {'strike': strike}
                                
                                # Mapear nombres de columnas
                                col_name = key.replace('implied_volatility', 'impliedVolatility')
                                calls_by_strike[strike][col_name] = row['Value']
                    
                    # Extraer puts consolidando por strike
                    for key in ['volume', 'open_interest', 'implied_volatility']:
                        if key in results and not results[key].empty:
                            puts_df = results[key][
                                (results[key]['Expiration'] == expiry) & 
                                (results[key]['Option_Type'] == 'Put')
                            ]
                            for _, row in puts_df.iterrows():
                                strike = row['Strike']
                                if strike not in puts_by_strike:
                                    puts_by_strike[strike] = {'strike': strike}
                                
                                # Mapear nombres de columnas
                                col_name = key.replace('implied_volatility', 'impliedVolatility')
                                puts_by_strike[strike][col_name] = row['Value']
                    
                    if calls_by_strike or puts_by_strike:
                        options_data_for_professional[expiry] = {
                            'calls': pd.DataFrame(list(calls_by_strike.values())) if calls_by_strike else pd.DataFrame(),
                            'puts': pd.DataFrame(list(puts_by_strike.values())) if puts_by_strike else pd.DataFrame()
                        }
                
                # Usar calculador profesional si hay datos - USAR DATOS DIRECTOS DE YFINANCE
                try:
                    if current_price:
                        logger.info("Usando calculador profesional Black-Scholes para GEX/DEX")
                        
                        # DEBUGGING: Verificar datos antes de pasarlos al calculador profesional
                        logger.error("=== VERIFICANDO DATOS PARA CALCULADOR PROFESIONAL ===")
                        if hasattr(self, '_raw_options_data') and self._raw_options_data:
                            for exp_date, data in self._raw_options_data.items():
                                logger.error(f"Expiration {exp_date}:")
                                if 'calls' in data and not data['calls'].empty:
                                    calls_sample = data['calls'].head(3)
                                    logger.error(f"  Calls sample ({len(data['calls'])} total):")
                                    for idx, row in calls_sample.iterrows():
                                        logger.error(f"    Strike {row['strike']}: OI={row.get('openInterest')}, IV={row.get('impliedVolatility')}, Vol={row.get('volume')}")
                                if 'puts' in data and not data['puts'].empty:
                                    puts_sample = data['puts'].head(3)
                                    logger.error(f"  Puts sample ({len(data['puts'])} total):")
                                    for idx, row in puts_sample.iterrows():
                                        logger.error(f"    Strike {row['strike']}: OI={row.get('openInterest')}, IV={row.get('impliedVolatility')}, Vol={row.get('volume')}")
                        
                        # En lugar de reestructurar datos, usar directamente los datos crudos de yfinance
                        professional_results = self._calculate_professional_from_raw_data(results, current_price)
                        
                        if professional_results is not None and isinstance(professional_results, pd.DataFrame) and not professional_results.empty:
                            logger.info(f"Calculados valores profesionales para {len(professional_results)} strikes")
                            
                            # Almacenar resultados profesionales para combinar con básicos
                            results['professional_exposure_table'] = professional_results
                            
                            # Continuar con el método básico también para comparar
                            logger.info("Calculados valores profesionales, agregando cálculos básicos para comparación")
                        else:
                            logger.warning("Calculador profesional no devolvió datos válidos")
                except Exception as prof_error:
                    logger.error(f"Error en calculador profesional: {prof_error}")

            except Exception as e:
                logger.warning(f"Error usando calculador profesional: {e}, usando método básico")
            
            # Fallback: método básico original
            if not all(key in results and not results[key].empty for key in ['gex', 'dex', 'gev', 'dev']):
                logger.warning("Missing required exposure data for combined table calculation")
                # Crear tabla vacía para evitar errores
                results['combined_exposure_table'] = pd.DataFrame({
                    'Strike': [],
                    'Expiration': [],
                    'GEX_Combined': [],
                    'DEX_Combined': [],
                    'GEV_Combined': [],
                    'DEV_Combined': []
                })
                return
            
            # Combinar todos los datos por strike y expiration
            combined_rows = []
            
            # Obtener todos los strikes únicos
            strikes_expiries = set()
            for metric in ['gex', 'dex', 'gev', 'dev']:
                for _, row in results[metric].iterrows():
                    if row['Option_Type'] in ['Call', 'Put']:  # Excluir Combined ya calculados
                        strikes_expiries.add((row['Strike'], row['Expiration']))
            
            for strike, expiry in strikes_expiries:
                try:
                    strike_data = {
                        'Strike': strike,
                        'Expiration': expiry
                    }
                    
                    # Calcular cada métrica sumando Call + Put con signos correctos
                    for metric in ['GEX', 'DEX', 'GEV', 'DEV']:
                        call_value = 0
                        put_value = 0
                        
                        # Obtener valores de Call y Put
                        metric_data = results[metric.lower()]
                        call_data = metric_data[
                            (metric_data['Strike'] == strike) & 
                            (metric_data['Expiration'] == expiry) &
                            (metric_data['Option_Type'] == 'Call')
                        ]
                        put_data = metric_data[
                            (metric_data['Strike'] == strike) & 
                            (metric_data['Expiration'] == expiry) &
                            (metric_data['Option_Type'] == 'Put')
                        ]
                        
                        if not call_data.empty:
                            call_value = call_data.iloc[0]['Value']
                            if pd.isna(call_value) or not isinstance(call_value, (int, float)):
                                call_value = 0
                        if not put_data.empty:
                            put_value = put_data.iloc[0]['Value']
                            if pd.isna(put_value) or not isinstance(put_value, (int, float)):
                                put_value = 0
                        
                        # Para GEX y DEX, aplicar signos según ITM/OTM
                        if metric in ['GEX', 'DEX'] and current_price:
                            if strike < current_price:  # Call ITM, Put OTM
                                # Call contribuye positivo, Put contribuye negativo  
                                combined_value = call_value - put_value
                            else:  # Call OTM, Put ITM
                                # Call contribuye negativo, Put contribuye positivo
                                combined_value = -call_value + put_value
                        else:
                            # Para GEV y DEV, suma simple
                            combined_value = call_value + put_value
                        
                        # Validar que el valor combinado no sea NaN
                        if pd.isna(combined_value) or not isinstance(combined_value, (int, float)):
                            combined_value = 0
                        
                        strike_data[f'{metric}_Combined'] = combined_value
                    
                    combined_rows.append(strike_data)
                    
                except Exception as e:
                    logger.warning(f"Error calculating combined exposure for strike {strike}: {str(e)}")
                    continue
            
            if combined_rows:
                # Crear DataFrame y ordenar por Expiration y luego por Strike (de mayor a menor)
                df = pd.DataFrame(combined_rows)
                df = df.sort_values(['Expiration', 'Strike'], ascending=[True, False])
                
                # Filtrar para mostrar solo 25 contratos arriba y 25 abajo del precio actual
                if current_price:
                    filtered_rows = []
                    for expiry in df['Expiration'].unique():
                        expiry_data = df[df['Expiration'] == expiry].copy()
                        
                        # Ordenar todos los strikes de este vencimiento de mayor a menor
                        expiry_data = expiry_data.sort_values('Strike', ascending=False)
                        
                        # Tomar solo los 50 strikes más relevantes (cerca del precio actual)
                        # Encontrar el índice del strike más cercano al precio actual
                        closest_idx = (expiry_data['Strike'] - current_price).abs().idxmin()
                        closest_position = expiry_data.index.get_loc(closest_idx)
                        
                        # Tomar 25 strikes arriba y 25 abajo del más cercano
                        start_idx = max(0, closest_position - 25)
                        end_idx = min(len(expiry_data), closest_position + 25)
                        
                        filtered_expiry = expiry_data.iloc[start_idx:end_idx]
                        filtered_rows.append(filtered_expiry)
                    
                    if filtered_rows:
                        df = pd.concat(filtered_rows, ignore_index=True)
                        df = df.sort_values(['Expiration', 'Strike'], ascending=[True, False])
                
                # Agregar metadatos para identificar el método de cálculo
                df['Calculation_Method'] = 'Basic'
                
                # Si tenemos resultados profesionales, combinar ambos métodos
                if 'professional_exposure_table' in results and not results['professional_exposure_table'].empty:
                    # Agregar identificador a los datos profesionales
                    professional_df = results['professional_exposure_table'].copy()
                    professional_df['Calculation_Method'] = 'Professional'
                    
                    # Eliminar duplicados del DataFrame profesional por Strike y Expiration
                    professional_df = professional_df.drop_duplicates(subset=['Strike', 'Expiration'], keep='first')
                    
                    # Combinar ambos DataFrames en uno solo
                    combined_df = pd.concat([df, professional_df], ignore_index=True)
                    combined_df = combined_df.sort_values(['Calculation_Method', 'Expiration', 'Strike'], 
                                                        ascending=[True, True, False])
                    
                    # Crear estructura de datos que incluye ambos métodos
                    results['combined_exposure_table'] = {
                        'data': combined_df.to_dict('records'),
                        'metadata': {
                            'basic_method_count': len(df),
                            'professional_method_count': len(professional_df),
                            'both_available': True
                        }
                    }
                    logger.info(f"Creada tabla combinada: {len(df)} strikes (básico) + {len(professional_df)} strikes (profesional)")
                else:
                    # Solo método básico
                    results['combined_exposure_table'] = {
                        'data': df.to_dict('records'),
                        'metadata': {
                            'basic_method_count': len(df),
                            'professional_method_count': 0,
                            'both_available': False
                        }
                    }
                    logger.info(f"Created combined exposure table with {len(df)} strikes (basic method only)")
            
        except Exception as e:
            logger.error(f"Error calculating combined exposure table: {str(e)}")
    
    def _calculate_professional_from_raw_data(self, results: Dict, current_price: float) -> pd.DataFrame:
        """
        Calcula datos profesionales directamente desde los datos crudos almacenados
        """
        try:
            # Usar los datos directos que ya almacenamos en _process_yfinance_data
            if not hasattr(self, '_raw_options_data'):
                logger.warning("No hay datos crudos disponibles para cálculo profesional")
                return pd.DataFrame()
            
            professional_rows = []
            
            for expiry, expiry_data in self._raw_options_data.items():
                time_to_exp = self.professional_calculator.calculate_time_to_expiration(expiry)
                
                # Procesar calls
                if 'calls' in expiry_data and not expiry_data['calls'].empty:
                    for _, row in expiry_data['calls'].iterrows():
                        strike = row['strike']
                        open_interest = row.get('openInterest', 0)
                        implied_vol = row.get('impliedVolatility', 0)
                        
                        if open_interest > 0 and implied_vol > 0:
                            gamma = self.professional_calculator.black_scholes_gamma(
                                S=current_price, K=strike, T=time_to_exp, 
                                r=0.05, sigma=implied_vol, option_type='call'
                            )
                            delta = self.professional_calculator.black_scholes_delta(
                                S=current_price, K=strike, T=time_to_exp, 
                                r=0.05, sigma=implied_vol, option_type='call'
                            )
                            
                            call_gex = gamma * open_interest * 100 * (current_price ** 2) * 0.01
                            call_dex = delta * open_interest * 100 * current_price
                            
                            logger.debug(f"Professional Call {strike}: Gamma={gamma:.6f}, Delta={delta:.6f}, GEX={call_gex:.2f}")
                            
                            # Obtener volume real para GEV/DEV
                            volume = row.get('volume', 0)
                            
                            # GEV = Gamma × Volume × 100 × (Spot Price)² × 0.01
                            call_gev = gamma * volume * 100 * (current_price ** 2) * 0.01
                            # DEV = Delta × Volume × 100 × Spot Price  
                            call_dev = delta * volume * 100 * current_price
                            
                            professional_rows.append({
                                'Strike': strike,
                                'Expiration': expiry,
                                'GEX_Combined': call_gex,
                                'DEX_Combined': call_dex,
                                'GEV_Combined': call_gev,
                                'DEV_Combined': call_dev,
                                'Calculation_Method': 'Professional'
                            })
                
                # Procesar puts
                if 'puts' in expiry_data and not expiry_data['puts'].empty:
                    for _, row in expiry_data['puts'].iterrows():
                        strike = row['strike']
                        open_interest = row.get('openInterest', 0)
                        implied_vol = row.get('impliedVolatility', 0)
                        
                        if open_interest > 0 and implied_vol > 0:
                            gamma = self.professional_calculator.black_scholes_gamma(
                                S=current_price, K=strike, T=time_to_exp, 
                                r=0.05, sigma=implied_vol, option_type='put'
                            )
                            delta = self.professional_calculator.black_scholes_delta(
                                S=current_price, K=strike, T=time_to_exp, 
                                r=0.05, sigma=implied_vol, option_type='put'
                            )
                            
                            # Para puts, GEX negativo por convención
                            put_gex = -gamma * open_interest * 100 * (current_price ** 2) * 0.01
                            put_dex = delta * open_interest * 100 * current_price
                            
                            logger.debug(f"Professional Put {strike}: Gamma={gamma:.6f}, Delta={delta:.6f}, GEX={put_gex:.2f}")
                            
                            # Obtener volume real para GEV/DEV
                            volume = row.get('volume', 0)
                            
                            # GEV = Gamma × Volume × 100 × (Spot Price)² × 0.01
                            put_gev = gamma * volume * 100 * (current_price ** 2) * 0.01
                            # DEV = Delta × Volume × 100 × Spot Price
                            put_dev = delta * volume * 100 * current_price
                            
                            professional_rows.append({
                                'Strike': strike,
                                'Expiration': expiry,
                                'GEX_Combined': put_gex,
                                'DEX_Combined': put_dex,
                                'GEV_Combined': put_gev,
                                'DEV_Combined': put_dev,
                                'Calculation_Method': 'Professional'
                            })
            
            if professional_rows:
                df = pd.DataFrame(professional_rows)
                logger.info(f"Calculados {len(df)} strikes profesionales con datos reales")
                return df
            else:
                logger.warning("No se pudieron calcular datos profesionales - sin open interest válido")
                return pd.DataFrame()
                
        except Exception as e:
            logger.error(f"Error calculando datos profesionales desde raw data: {e}")
            return pd.DataFrame()
    
    def get_multiple_expirations(self, symbol: str) -> Dict[str, Dict[str, pd.DataFrame]]:
        """
        Get options data for multiple expiration dates
        """
        try:
            options_url = f"{self.base_url}/v7/finance/options/{symbol}"
            response = self.session.get(options_url, timeout=30)
            
            if response.status_code != 200:
                return {}
            
            data = response.json()
            option_data = data['optionChain']['result'][0]
            
            # Get available expiration dates
            expirations = option_data.get('expirationDates', [])
            
            results = {}
            
            for exp_timestamp in expirations[:3]:  # Limit to first 3 expirations
                exp_date = datetime.fromtimestamp(exp_timestamp).strftime('%Y-%m-%d')
                
                # Get data for this specific expiration
                exp_url = f"{options_url}?date={exp_timestamp}"
                exp_response = self.session.get(exp_url, timeout=30)
                
                if exp_response.status_code == 200:
                    exp_data = exp_response.json()
                    # Process this expiration's data
                    # Implementation would be similar to get_options_data
                    pass
                
                time.sleep(1)  # Rate limiting
            
            return results
            
        except Exception as e:
            logger.error(f"Error fetching multiple expirations: {str(e)}")
            return {}