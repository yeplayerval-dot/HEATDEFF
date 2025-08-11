"""
Multi-Source Options Data Scraper
Integra múltiples fuentes de datos para crear versiones de cálculo profesional
"""

import logging
import pandas as pd
from typing import Dict, Optional
from yahoo_options_scraper import YahooOptionsScraper
from optionistics_scraper import OptionisticsOptionsScraper
import yfinance as yf

logger = logging.getLogger(__name__)

class MultiSourceOptionsScraper:
    """Scraper que combina múltiples fuentes para generar versiones profesionales"""
    
    def __init__(self):
        self.yahoo_scraper = YahooOptionsScraper()
        self.optionistics_scraper = OptionisticsOptionsScraper()
        
    def get_multi_version_data(self, symbol: str) -> Dict:
        """
        Obtiene datos de múltiples fuentes y crea diferentes versiones de cálculo
        """
        try:
            logger.info(f"Iniciando scraping multi-fuente para {symbol}")
            
            # Versión 1: Yahoo Finance básico (actual)
            yahoo_data = self.yahoo_scraper.get_options_data(symbol, limit_expirations=3)
            
            # Versión 2: Yahoo Finance profesional (Black-Scholes mejorado)
            yahoo_professional = self._enhance_yahoo_data(yahoo_data, symbol)
            
            # Versión 3: Optionistics con griegos reales
            optionistics_data = self.optionistics_scraper.get_options_data_with_greeks(symbol)
            
            # Crear estructura unificada
            unified_data = self._create_unified_structure(
                yahoo_basic=yahoo_data,
                yahoo_professional=yahoo_professional,
                optionistics=optionistics_data,
                symbol=symbol
            )
            
            return unified_data
            
        except Exception as e:
            logger.error(f"Error en scraping multi-fuente: {e}")
            return {'success': False, 'error': str(e)}
    
    def _enhance_yahoo_data(self, yahoo_data: Dict, symbol: str) -> Dict:
        """
        Mejora los datos de Yahoo Finance con cálculos profesionales
        """
        try:
            if not yahoo_data or 'combined_exposure_table' not in yahoo_data:
                return {'success': False, 'error': 'No hay datos de Yahoo para mejorar'}
            
            # Obtener precio actual
            current_price = yahoo_data.get('current_price')
            if not current_price:
                ticker = yf.Ticker(symbol)
                current_price = ticker.info.get('currentPrice', 0)
            
            # Recalcular con metodología profesional mejorada
            enhanced_data = []
            
            if hasattr(self.yahoo_scraper, '_raw_options_data'):
                for expiry, expiry_data in self.yahoo_scraper._raw_options_data.items():
                    # Usar datos reales de yfinance con cálculos mejorados
                    enhanced_strikes = self._calculate_enhanced_metrics(
                        expiry_data, current_price, expiry
                    )
                    enhanced_data.extend(enhanced_strikes)
            
            return {
                'success': True,
                'method': 'Yahoo_Professional_Enhanced',
                'data': enhanced_data,
                'current_price': current_price
            }
            
        except Exception as e:
            logger.error(f"Error mejorando datos de Yahoo: {e}")
            return {'success': False, 'error': str(e)}
    
    def _calculate_enhanced_metrics(self, expiry_data: Dict, current_price: float, expiry: str) -> list:
        """
        Calcula métricas mejoradas usando datos reales de yfinance
        """
        enhanced_strikes = []
        
        try:
            # Combinar calls y puts por strike
            strikes_combined = {}
            
            # Procesar calls
            if 'calls' in expiry_data and not expiry_data['calls'].empty:
                for _, row in expiry_data['calls'].iterrows():
                    strike = row['strike']
                    if strike not in strikes_combined:
                        strikes_combined[strike] = {'call': None, 'put': None}
                    strikes_combined[strike]['call'] = row.to_dict()
            
            # Procesar puts
            if 'puts' in expiry_data and not expiry_data['puts'].empty:
                for _, row in expiry_data['puts'].iterrows():
                    strike = row['strike']
                    if strike not in strikes_combined:
                        strikes_combined[strike] = {'call': None, 'put': None}
                    strikes_combined[strike]['put'] = row.to_dict()
            
            # Calcular métricas combinadas
            for strike, options in strikes_combined.items():
                call_data = options['call']
                put_data = options['put']
                
                # Usar datos reales de open interest e implied volatility
                call_oi = call_data.get('openInterest', 0) if call_data else 0
                put_oi = put_data.get('openInterest', 0) if put_data else 0
                call_iv = call_data.get('impliedVolatility', 0.2) if call_data else 0.2
                put_iv = put_data.get('impliedVolatility', 0.2) if put_data else 0.2
                
                # Calcular griegos profesionales
                call_gex = call_dex = put_gex = put_dex = 0
                
                if call_oi > 0:
                    call_gex, call_dex = self._calculate_professional_greeks(
                        current_price, strike, call_iv, call_oi, 'call'
                    )
                
                if put_oi > 0:
                    put_gex, put_dex = self._calculate_professional_greeks(
                        current_price, strike, put_iv, put_oi, 'put'
                    )
                
                # Combinar según metodología profesional
                combined_gex = call_gex + put_gex  # Put GEX ya incluye signo negativo
                combined_dex = call_dex + put_dex
                
                enhanced_strikes.append({
                    'Strike': strike,
                    'Expiration': expiry,
                    'GEX_Combined': combined_gex,
                    'DEX_Combined': combined_dex,
                    'GEV_Combined': combined_gex * current_price,
                    'DEV_Combined': combined_dex * current_price,
                    'Call_OI': call_oi,
                    'Put_OI': put_oi,
                    'Call_IV': call_iv,
                    'Put_IV': put_iv,
                    'Calculation_Method': 'Yahoo_Professional_Enhanced'
                })
                
        except Exception as e:
            logger.error(f"Error calculando métricas mejoradas: {e}")
        
        return enhanced_strikes
    
    def _calculate_professional_greeks(self, S: float, K: float, iv: float, oi: int, option_type: str) -> tuple:
        """
        Calcula griegos profesionales usando Black-Scholes
        """
        try:
            from scipy.stats import norm
            import math
            
            # Parámetros
            T = 0.25  # 3 meses aprox
            r = 0.05  # Tasa libre de riesgo
            sigma = iv
            
            # Black-Scholes
            d1 = (math.log(S/K) + (r + 0.5*sigma**2)*T) / (sigma*math.sqrt(T))
            d2 = d1 - sigma*math.sqrt(T)
            
            # Gamma (igual para calls y puts)
            gamma = norm.pdf(d1) / (S * sigma * math.sqrt(T))
            
            # Delta
            if option_type == 'call':
                delta = norm.cdf(d1)
            else:
                delta = norm.cdf(d1) - 1
            
            # GEX y DEX profesionales
            gex = gamma * oi * 100 * (S ** 2) * 0.01
            if option_type == 'put':
                gex = -gex  # Convención para puts
            
            dex = delta * oi * 100 * S
            
            return gex, dex
            
        except Exception as e:
            logger.error(f"Error calculando griegos profesionales: {e}")
            return 0, 0
    
    def _create_unified_structure(self, yahoo_basic: Dict, yahoo_professional: Dict, 
                                optionistics: Dict, symbol: str) -> Dict:
        """
        Crea estructura unificada con múltiples versiones
        """
        try:
            unified_data = {
                'symbol': symbol,
                'current_price': yahoo_basic.get('current_price', 0),
                'timestamp': yahoo_basic.get('timestamp'),
                'versions': {
                    'basic': yahoo_basic,
                    'professional_enhanced': yahoo_professional,
                    'optionistics': optionistics
                },
                'combined_exposure_table': None,
                'metadata': {
                    'versions_available': [],
                    'recommended_version': 'professional_enhanced'
                }
            }
            
            # Combinar todas las versiones en una tabla unificada
            combined_data = []
            
            # Agregar datos básicos de Yahoo
            if yahoo_basic.get('combined_exposure_table', {}).get('data'):
                for row in yahoo_basic['combined_exposure_table']['data']:
                    row['Calculation_Method'] = 'Basic'
                    combined_data.append(row)
                unified_data['metadata']['versions_available'].append('Basic')
            
            # Agregar datos profesionales mejorados
            if yahoo_professional.get('success') and yahoo_professional.get('data'):
                combined_data.extend(yahoo_professional['data'])
                unified_data['metadata']['versions_available'].append('Professional_Enhanced')
            
            # Agregar datos de Optionistics
            if optionistics.get('success') and optionistics.get('options_data'):
                optionistics_processed = self.optionistics_scraper.calculate_professional_gex_dex(
                    optionistics['options_data'], 
                    optionistics.get('current_price', unified_data['current_price'])
                )
                if not optionistics_processed.empty:
                    for _, row in optionistics_processed.iterrows():
                        combined_data.append(row.to_dict())
                    unified_data['metadata']['versions_available'].append('Optionistics')
            
            # Crear tabla combinada final
            if combined_data:
                df = pd.DataFrame(combined_data)
                df = df.sort_values(['Calculation_Method', 'Expiration', 'Strike'], 
                                  ascending=[True, True, False])
                
                unified_data['combined_exposure_table'] = {
                    'data': df.to_dict('records'),
                    'columns': df.columns.tolist(),
                    'metadata': {
                        'total_rows': len(df),
                        'versions_available': unified_data['metadata']['versions_available'],
                        'both_available': len(unified_data['metadata']['versions_available']) > 1
                    }
                }
            
            return unified_data
            
        except Exception as e:
            logger.error(f"Error creando estructura unificada: {e}")
            return yahoo_basic  # Fallback a datos básicos