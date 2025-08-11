import requests
import json
import logging
from datetime import datetime
from typing import Dict, Optional
import time

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

class GexBotRequestsScraper:
    """
    Scraper alternativo para GexBot usando requests en lugar de Playwright.
    Intenta obtener datos de gamma y delta exposure directamente de la API de GexBot.
    """
    
    def __init__(self):
        self.session = requests.Session()
        self.base_url = "https://www.gexbot.com"
        
        # Headers para simular un navegador real
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
    
    def test_site_access(self) -> Dict:
        """
        Prueba el acceso básico a GexBot.com y analiza qué endpoints están disponibles
        """
        try:
            logger.info("Probando acceso a GexBot.com...")
            
            # Intentar acceder a la página principal
            response = self.session.get(self.base_url, timeout=15)
            logger.info(f"Status code para página principal: {response.status_code}")
            
            result = {
                'main_page_accessible': response.status_code == 200,
                'status_code': response.status_code,
                'content_length': len(response.text),
                'requires_javascript': 'javascript' in response.text.lower() or 'js' in response.text.lower(),
                'has_api_endpoints': False,
                'possible_endpoints': [],
                'timestamp': datetime.now().isoformat()
            }
            
            if response.status_code == 200:
                content = response.text.lower()
                
                # Buscar posibles endpoints de API
                api_indicators = [
                    '/api/', '/data/', '/chart/', '/ticker/', 
                    '/gamma/', '/delta/', '/gex/', '/dex/'
                ]
                
                for indicator in api_indicators:
                    if indicator in content:
                        result['possible_endpoints'].append(indicator)
                        result['has_api_endpoints'] = True
                
                # Verificar si es una single page application
                result['is_spa'] = any(x in content for x in ['react', 'angular', 'vue', 'build/', 'chunk'])
                
                # Buscar referencias a datos en tiempo real
                result['mentions_realtime'] = 'real' in content and 'time' in content
                result['mentions_gamma'] = 'gamma' in content or 'gex' in content
                result['mentions_delta'] = 'delta' in content or 'dex' in content
            
            return result
            
        except Exception as e:
            logger.error(f"Error probando acceso a GexBot: {e}")
            return {
                'main_page_accessible': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def try_api_endpoints(self, ticker: str) -> Dict:
        """
        Intenta diferentes endpoints posibles para obtener datos del ticker
        """
        ticker_upper = ticker.upper()
        
        # Posibles endpoints a probar
        endpoints_to_try = [
            f"/api/ticker/{ticker_upper}",
            f"/api/data/{ticker_upper}",
            f"/api/gamma/{ticker_upper}",
            f"/api/delta/{ticker_upper}",
            f"/api/gex/{ticker_upper}",
            f"/api/dex/{ticker_upper}",
            f"/data/{ticker_upper}",
            f"/chart/{ticker_upper}",
            f"/{ticker_upper}/data",
            f"/{ticker_upper}",
        ]
        
        results = {
            'ticker': ticker_upper,
            'successful_endpoints': [],
            'failed_endpoints': [],
            'data_found': {},
            'timestamp': datetime.now().isoformat()
        }
        
        for endpoint in endpoints_to_try:
            try:
                url = self.base_url + endpoint
                logger.info(f"Probando endpoint: {url}")
                
                response = self.session.get(url, timeout=10)
                
                endpoint_result = {
                    'endpoint': endpoint,
                    'status_code': response.status_code,
                    'content_type': response.headers.get('content-type', ''),
                    'content_length': len(response.text),
                    'has_json_data': False,
                    'has_gamma_data': False,
                    'has_delta_data': False
                }
                
                if response.status_code == 200:
                    content = response.text.lower()
                    
                    # Verificar si contiene JSON
                    try:
                        json_data = response.json()
                        endpoint_result['has_json_data'] = True
                        endpoint_result['json_keys'] = list(json_data.keys()) if isinstance(json_data, dict) else []
                    except:
                        pass
                    
                    # Buscar indicadores de datos de gamma/delta
                    gamma_indicators = ['gamma', 'gex', 'exposure']
                    delta_indicators = ['delta', 'dex', 'hedge']
                    
                    endpoint_result['has_gamma_data'] = any(indicator in content for indicator in gamma_indicators)
                    endpoint_result['has_delta_data'] = any(indicator in content for indicator in delta_indicators)
                    
                    if endpoint_result['has_gamma_data'] or endpoint_result['has_delta_data']:
                        results['data_found'][endpoint] = {
                            'response': response.text[:1000],  # Primeros 1000 caracteres
                            'headers': dict(response.headers),
                            'has_gamma': endpoint_result['has_gamma_data'],
                            'has_delta': endpoint_result['has_delta_data']
                        }
                    
                    results['successful_endpoints'].append(endpoint_result)
                    logger.info(f"Endpoint {endpoint} exitoso (status: {response.status_code})")
                    
                else:
                    endpoint_result['error'] = f"HTTP {response.status_code}"
                    results['failed_endpoints'].append(endpoint_result)
                
                # Pausa breve para no sobrecargar el servidor
                time.sleep(0.5)
                
            except Exception as e:
                logger.warning(f"Error probando endpoint {endpoint}: {e}")
                results['failed_endpoints'].append({
                    'endpoint': endpoint,
                    'error': str(e)
                })
        
        return results
    
    def extract_gamma_delta_data(self, ticker: str) -> Optional[Dict]:
        """
        Intenta extraer datos reales de gamma y delta para el ticker
        """
        try:
            # Primero probar acceso básico
            access_result = self.test_site_access()
            if not access_result.get('main_page_accessible'):
                return {
                    'ticker': ticker.upper(),
                    'success': False,
                    'error': 'No se puede acceder a GexBot.com',
                    'access_result': access_result
                }
            
            # Probar diferentes endpoints
            api_result = self.try_api_endpoints(ticker)
            
            # Analizar si encontramos datos útiles
            has_useful_data = len(api_result.get('data_found', {})) > 0
            
            result = {
                'ticker': ticker.upper(),
                'success': has_useful_data,
                'timestamp': datetime.now().isoformat(),
                'source': 'GexBot (via requests)',
                'site_access': access_result,
                'api_results': api_result,
                'gamma_data': {},
                'delta_data': {},
                'strikes_data': []
            }
            
            # Si encontramos datos, intentar procesarlos
            if has_useful_data:
                for endpoint, data in api_result['data_found'].items():
                    try:
                        # Intentar parsear JSON si es posible
                        if 'application/json' in data.get('headers', {}).get('content-type', ''):
                            json_data = json.loads(data['response'])
                            
                            # Buscar estructuras que puedan contener datos de strikes
                            if isinstance(json_data, dict):
                                # Buscar keys que puedan contener datos de options
                                for key in json_data:
                                    value = json_data[key]
                                    if isinstance(value, list) and len(value) > 0:
                                        # Podría ser una lista de strikes
                                        if isinstance(value[0], dict) and any(k in str(value[0]).lower() for k in ['strike', 'gamma', 'delta']):
                                            result['strikes_data'] = value
                                            break
                    except Exception as e:
                        logger.warning(f"Error procesando datos de {endpoint}: {e}")
            
            return result
            
        except Exception as e:
            logger.error(f"Error extrayendo datos de GexBot: {e}")
            return {
                'ticker': ticker.upper(),
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }


def test_gexbot_requests_scraper(ticker='SPY'):
    """
    Función de prueba para el scraper de requests
    """
    logger.info(f"Probando scraper de requests con ticker: {ticker}")
    
    scraper = GexBotRequestsScraper()
    result = scraper.extract_gamma_delta_data(ticker)
    
    print("=== RESULTADO DEL SCRAPER DE REQUESTS ===")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    
    return result


if __name__ == "__main__":
    # Ejecutar prueba
    test_gexbot_requests_scraper('SPY')