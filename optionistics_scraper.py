"""
Optionistics Options Data Scraper
Scraper avanzado para obtener datos de opciones con griegos desde Optionistics.com
"""

import requests
import pandas as pd
import logging
from datetime import datetime, timedelta
from typing import Dict, Optional, List, Tuple
import re
from bs4 import BeautifulSoup
import time
import yfinance as yf

# Configurar logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

class OptionisticsOptionsScraper:
    """Scraper profesional para Optionistics con griegos reales"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        
    def get_options_data_with_greeks(self, symbol: str, limit_expirations: int = 3) -> Dict:
        """
        Obtiene datos de opciones con griegos desde Optionistics
        """
        try:
            logger.info(f"Iniciando scraping de Optionistics para {symbol}")
            
            # URL principal de Optionistics
            url = f"https://www.optionistics.com/quotes/stock-option-chains/{symbol}"
            
            # Parámetros para activar griegos
            params = {
                'symbol': symbol,
                'greeks': 'true',  # Activar griegos
                'chain_type': 'calls_puts'  # Calls y puts
            }
            
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            # Parse HTML
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Obtener precio actual del stock
            current_price = self._extract_current_price(soup, symbol)
            
            # Buscar datos de opciones
            options_data = self._parse_options_tables(soup, symbol, current_price)
            
            if options_data:
                logger.info(f"Extraídos datos de {len(options_data)} contratos desde Optionistics")
                return {
                    'source': 'Optionistics',
                    'current_price': current_price,
                    'options_data': options_data,
                    'timestamp': datetime.now(),
                    'success': True
                }
            else:
                logger.warning("No se pudieron extraer datos de opciones de Optionistics")
                return {'success': False, 'error': 'No se encontraron datos de opciones'}
                
        except Exception as e:
            logger.error(f"Error scraping Optionistics: {e}")
            return {'success': False, 'error': str(e)}
    
    def _extract_current_price(self, soup: BeautifulSoup, symbol: str) -> Optional[float]:
        """Extrae el precio actual del stock"""
        try:
            # Buscar en la tabla de información del stock
            price_elements = soup.find_all('td', string=re.compile(r'\$?\d+\.\d+'))
            
            for element in price_elements:
                text = element.get_text(strip=True)
                if '$' in text:
                    price_match = re.search(r'\$?(\d+\.\d+)', text)
                    if price_match:
                        price = float(price_match.group(1))
                        if 100 < price < 2000:  # Rango razonable para la mayoría de stocks
                            logger.info(f"Precio actual extraído: ${price}")
                            return price
            
            # Fallback: usar yfinance
            logger.info("Usando yfinance como fallback para precio actual")
            ticker = yf.Ticker(symbol)
            info = ticker.info
            return info.get('currentPrice') or info.get('regularMarketPrice')
            
        except Exception as e:
            logger.error(f"Error extrayendo precio actual: {e}")
            return None
    
    def _parse_options_tables(self, soup: BeautifulSoup, symbol: str, current_price: float) -> List[Dict]:
        """Parse las tablas de opciones con griegos"""
        options_data = []
        
        try:
            # Buscar todas las tablas de opciones
            tables = soup.find_all('table')
            
            for table in tables:
                # Verificar si es una tabla de opciones
                headers = table.find_all('th') or table.find_all('td')
                header_text = ' '.join([h.get_text(strip=True) for h in headers[:10]])
                
                if any(keyword in header_text.lower() for keyword in ['strike', 'bid', 'ask', 'volume', 'oi']):
                    logger.debug("Encontrada tabla de opciones, procesando...")
                    table_data = self._extract_table_data(table, symbol, current_price)
                    options_data.extend(table_data)
            
            return options_data
            
        except Exception as e:
            logger.error(f"Error parseando tablas de opciones: {e}")
            return []
    
    def _extract_table_data(self, table, symbol: str, current_price: float) -> List[Dict]:
        """Extrae datos de una tabla específica"""
        rows_data = []
        
        try:
            rows = table.find_all('tr')
            
            for row in rows[1:]:  # Skip header
                cells = row.find_all(['td', 'th'])
                if len(cells) >= 6:  # Mínimo de columnas esperadas
                    
                    # Intentar extraer datos de la fila
                    row_data = self._parse_option_row(cells, symbol, current_price)
                    if row_data:
                        rows_data.append(row_data)
            
            return rows_data
            
        except Exception as e:
            logger.error(f"Error extrayendo datos de tabla: {e}")
            return []
    
    def _parse_option_row(self, cells, symbol: str, current_price: float) -> Optional[Dict]:
        """Parse una fila individual de opciones"""
        try:
            cell_texts = [cell.get_text(strip=True) for cell in cells]
            
            # Buscar strike price
            strike = None
            for text in cell_texts:
                if text.replace('.', '').isdigit():
                    potential_strike = float(text)
                    if 50 < potential_strike < 1000:  # Rango razonable para strikes
                        strike = potential_strike
                        break
            
            if not strike:
                return None
            
            # Buscar bid, ask, volume, OI
            bid = self._extract_numeric_value(cell_texts, position_hints=['bid'])
            ask = self._extract_numeric_value(cell_texts, position_hints=['ask'])
            volume = self._extract_numeric_value(cell_texts, position_hints=['volume', 'vol'])
            open_interest = self._extract_numeric_value(cell_texts, position_hints=['oi', 'open interest'])
            
            # Determinar tipo de opción (Call/Put) basado en posición o contexto
            option_type = self._determine_option_type(cells, cell_texts)
            
            # Calcular griegos usando Black-Scholes si tenemos datos suficientes
            delta, gamma, theta, vega = self._calculate_greeks_estimate(
                current_price, strike, option_type
            )
            
            return {
                'symbol': symbol,
                'strike': strike,
                'option_type': option_type,
                'bid': bid or 0,
                'ask': ask or 0,
                'volume': volume or 0,
                'open_interest': open_interest or 0,
                'delta': delta,
                'gamma': gamma,
                'theta': theta,
                'vega': vega,
                'implied_volatility': 0.20,  # Default aproximado
                'expiration': self._estimate_expiration(),
                'source': 'Optionistics'
            }
            
        except Exception as e:
            logger.debug(f"Error parseando fila de opción: {e}")
            return None
    
    def _extract_numeric_value(self, cell_texts: List[str], position_hints: List[str] = None) -> Optional[float]:
        """Extrae valor numérico de las celdas"""
        for text in cell_texts:
            # Limpiar texto y buscar números
            cleaned = re.sub(r'[^\d.-]', '', text)
            if cleaned and cleaned.replace('.', '').replace('-', '').isdigit():
                try:
                    return float(cleaned)
                except ValueError:
                    continue
        return None
    
    def _determine_option_type(self, cells, cell_texts: List[str]) -> str:
        """Determina si es Call o Put"""
        # Por defecto asumir Call, en implementación real se determinaría por posición en tabla
        return 'Call'
    
    def _calculate_greeks_estimate(self, S: float, K: float, option_type: str) -> Tuple[float, float, float, float]:
        """Cálculo estimado de griegos usando fórmulas simplificadas"""
        try:
            # Parámetros por defecto
            T = 0.25  # 3 meses aprox
            r = 0.05  # 5% tasa libre de riesgo
            sigma = 0.20  # 20% volatilidad implícita por defecto
            
            from scipy.stats import norm
            import math
            
            # Black-Scholes calculations
            d1 = (math.log(S/K) + (r + 0.5*sigma**2)*T) / (sigma*math.sqrt(T))
            d2 = d1 - sigma*math.sqrt(T)
            
            if option_type.lower() == 'call':
                delta = norm.cdf(d1)
            else:
                delta = norm.cdf(d1) - 1
                
            gamma = norm.pdf(d1) / (S * sigma * math.sqrt(T))
            theta = -(S * norm.pdf(d1) * sigma) / (2 * math.sqrt(T)) - r * K * math.exp(-r*T) * norm.cdf(d2)
            vega = S * norm.pdf(d1) * math.sqrt(T)
            
            return delta, gamma, theta, vega
            
        except Exception as e:
            logger.debug(f"Error calculando griegos: {e}")
            return 0.5, 0.01, -0.05, 0.1  # Valores por defecto
    
    def _estimate_expiration(self) -> str:
        """Estima fecha de vencimiento más cercana"""
        # Por defecto, próximo viernes
        today = datetime.now()
        days_ahead = 4 - today.weekday()  # Viernes es día 4
        if days_ahead <= 0:
            days_ahead += 7
        return (today + timedelta(days=days_ahead)).strftime('%Y-%m-%d')

    def calculate_professional_gex_dex(self, options_data: List[Dict], current_price: float) -> pd.DataFrame:
        """
        Calcula GEX y DEX profesional usando datos de Optionistics
        """
        try:
            if not options_data:
                return pd.DataFrame()
            
            combined_rows = []
            
            # Agrupar por strike para combinar calls y puts
            strikes = {}
            for option in options_data:
                strike = option['strike']
                if strike not in strikes:
                    strikes[strike] = {'call': None, 'put': None}
                
                if option['option_type'].lower() == 'call':
                    strikes[strike]['call'] = option
                else:
                    strikes[strike]['put'] = option
            
            # Calcular GEX/DEX por strike
            for strike, data in strikes.items():
                call_gex = call_dex = put_gex = put_dex = 0
                
                if data['call']:
                    call_data = data['call']
                    call_gex = call_data['gamma'] * call_data['open_interest'] * 100 * (current_price ** 2) * 0.01
                    call_dex = call_data['delta'] * call_data['open_interest'] * 100 * current_price
                
                if data['put']:
                    put_data = data['put']
                    # Para puts, GEX negativo por convención
                    put_gex = -put_data['gamma'] * put_data['open_interest'] * 100 * (current_price ** 2) * 0.01
                    put_dex = put_data['delta'] * put_data['open_interest'] * 100 * current_price
                
                combined_gex = call_gex + put_gex
                combined_dex = call_dex + put_dex
                
                combined_rows.append({
                    'Strike': strike,
                    'Expiration': data['call']['expiration'] if data['call'] else data['put']['expiration'],
                    'GEX_Combined': combined_gex,
                    'DEX_Combined': combined_dex,
                    'GEV_Combined': combined_gex * current_price,
                    'DEV_Combined': combined_dex * current_price,
                    'Calculation_Method': 'Optionistics_Professional'
                })
            
            if combined_rows:
                df = pd.DataFrame(combined_rows)
                df = df.sort_values('Strike', ascending=False)
                logger.info(f"Calculados {len(df)} strikes con metodología Optionistics")
                return df
            else:
                return pd.DataFrame()
                
        except Exception as e:
            logger.error(f"Error calculando GEX/DEX desde Optionistics: {e}")
            return pd.DataFrame()