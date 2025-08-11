import requests
import json
import logging
import re
from datetime import datetime
from typing import Dict, Optional, List
import time
from bs4 import BeautifulSoup

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

class GexBotEnhancedScraper:
    """
    Scraper mejorado para GexBot que puede extraer datos de JavaScript embebido 
    o hacer peticiones a APIs internas que requieren tokens/autenticación.
    """
    
    def __init__(self):
        self.session = requests.Session()
        self.base_url = "https://www.gexbot.com"
        
        # Headers para simular un navegador real
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/javascript, */*; q=0.01',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Referer': 'https://www.gexbot.com/',
            'X-Requested-With': 'XMLHttpRequest',
        })
    
    def analyze_spa_structure(self) -> Dict:
        """
        Analiza la estructura de la SPA de GexBot para encontrar endpoints de API y tokens
        """
        try:
            logger.info("Analizando estructura de SPA de GexBot...")
            
            response = self.session.get(self.base_url, timeout=15)
            if response.status_code != 200:
                return {'success': False, 'error': f'HTTP {response.status_code}'}
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            result = {
                'success': True,
                'javascript_files': [],
                'api_endpoints': [],
                'config_data': {},
                'embedded_data': {},
                'websocket_urls': [],
                'token_patterns': []
            }
            
            # Buscar archivos JavaScript
            for script in soup.find_all('script', src=True):
                src = script.get('src')
                if src:
                    if not src.startswith('http'):
                        src = self.base_url + ('/' + src if not src.startswith('/') else src)
                    result['javascript_files'].append(src)
            
            # Buscar JavaScript embebido que pueda contener configuración
            for script in soup.find_all('script', src=False):
                script_content = script.string
                if script_content:
                    # Buscar patrones de configuración común
                    config_patterns = [
                        r'window\.__INITIAL_STATE__\s*=\s*({.*?});',
                        r'window\.APP_CONFIG\s*=\s*({.*?});',
                        r'window\.config\s*=\s*({.*?});',
                        r'API_BASE_URL\s*[:=]\s*["\']([^"\']+)["\']',
                        r'API_KEY\s*[:=]\s*["\']([^"\']+)["\']',
                        r'WS_URL\s*[:=]\s*["\']([^"\']+)["\']',
                    ]
                    
                    for pattern in config_patterns:
                        matches = re.findall(pattern, script_content, re.DOTALL)
                        if matches:
                            result['config_data'][pattern] = matches
                    
                    # Buscar URLs de API
                    api_urls = re.findall(r'["\'](?:https?://[^"\']+|/api/[^"\']+)["\']', script_content)
                    result['api_endpoints'].extend(api_urls)
                    
                    # Buscar WebSocket URLs
                    ws_urls = re.findall(r'["\']wss?://[^"\']+["\']', script_content)
                    result['websocket_urls'].extend(ws_urls)
                    
                    # Buscar tokens o claves
                    token_patterns = re.findall(r'["\']([a-zA-Z0-9_-]{20,})["\']', script_content)
                    result['token_patterns'].extend(token_patterns[:5])  # Solo primeros 5 para evitar spam
            
            # Limpiar duplicados
            result['api_endpoints'] = list(set(result['api_endpoints']))
            result['websocket_urls'] = list(set(result['websocket_urls']))
            
            return result
            
        except Exception as e:
            logger.error(f"Error analizando estructura SPA: {e}")
            return {'success': False, 'error': str(e)}
    
    def download_and_analyze_js(self, js_urls: List[str]) -> Dict:
        """
        Descarga y analiza archivos JavaScript para encontrar endpoints de API
        """
        result = {
            'analyzed_files': 0,
            'api_endpoints': [],
            'websocket_endpoints': [],
            'config_objects': [],
            'ticker_endpoints': []
        }
        
        for js_url in js_urls[:3]:  # Analizar solo los primeros 3 archivos
            try:
                logger.info(f"Analizando archivo JS: {js_url}")
                
                response = self.session.get(js_url, timeout=10)
                if response.status_code != 200:
                    continue
                
                js_content = response.text
                result['analyzed_files'] += 1
                
                # Buscar endpoints de API específicos para tickers
                ticker_patterns = [
                    r'/api/(?:ticker|symbol|stock)/([A-Z]+)',
                    r'/api/gex/([A-Z]+)',
                    r'/api/gamma/([A-Z]+)',
                    r'/api/delta/([A-Z]+)',
                    r'/data/([A-Z]+)',
                ]
                
                for pattern in ticker_patterns:
                    matches = re.findall(pattern, js_content)
                    if matches:
                        result['ticker_endpoints'].extend(matches)
                
                # Buscar URLs de API genéricos
                api_patterns = [
                    r'["\'](?:https?://[^"\']+/api/[^"\']*)["\']',
                    r'["\'](?:/api/[^"\']*)["\']',
                ]
                
                for pattern in api_patterns:
                    matches = re.findall(pattern, js_content)
                    result['api_endpoints'].extend(matches)
                
                # Buscar configuraciones de WebSocket
                ws_patterns = [
                    r'["\'](?:wss?://[^"\']+)["\']',
                ]
                
                for pattern in ws_patterns:
                    matches = re.findall(pattern, js_content)
                    result['websocket_endpoints'].extend(matches)
                
                # Pausa para evitar sobrecarga
                time.sleep(0.5)
                
            except Exception as e:
                logger.warning(f"Error analizando {js_url}: {e}")
                continue
        
        # Limpiar duplicados
        result['api_endpoints'] = list(set(result['api_endpoints']))
        result['websocket_endpoints'] = list(set(result['websocket_endpoints']))
        result['ticker_endpoints'] = list(set(result['ticker_endpoints']))
        
        return result
    
    def try_websocket_connection(self, ticker: str) -> Dict:
        """
        Intenta conectar via WebSocket para obtener datos en tiempo real
        """
        # Por ahora, solo simular la lógica - WebSocket requiere más dependencias
        return {
            'websocket_attempted': True,
            'success': False,
            'note': 'WebSocket connection requires additional libraries (websockets)',
            'ticker': ticker.upper()
        }
    
    def extract_real_gexbot_data(self, ticker: str) -> Dict:
        """
        Intenta extraer datos reales de GexBot usando múltiples métodos
        """
        ticker_upper = ticker.upper()
        
        try:
            # Paso 1: Analizar estructura SPA
            spa_analysis = self.analyze_spa_structure()
            
            if not spa_analysis.get('success'):
                return {
                    'success': False,
                    'error': 'No se pudo analizar la estructura de GexBot',
                    'details': spa_analysis
                }
            
            # Paso 2: Analizar archivos JavaScript
            js_analysis = {}
            if spa_analysis.get('javascript_files'):
                js_analysis = self.download_and_analyze_js(spa_analysis['javascript_files'])
            
            # Paso 3: Intentar endpoints descubiertos
            discovered_endpoints = []
            
            # Combinar endpoints de ambos análisis
            all_endpoints = (
                spa_analysis.get('api_endpoints', []) + 
                js_analysis.get('api_endpoints', [])
            )
            
            # Intentar endpoints con el ticker
            ticker_specific_endpoints = [
                f"/api/ticker/{ticker_upper}",
                f"/api/data/{ticker_upper}",
                f"/api/gex/{ticker_upper}",
                f"/api/gamma/{ticker_upper}",
                f"/api/delta/{ticker_upper}",
                f"/api/dex/{ticker_upper}",
                f"/data/{ticker_upper}",
                f"/{ticker_upper}/data",
                f"/{ticker_upper}",
            ]
            
            successful_calls = []
            
            for endpoint in ticker_specific_endpoints:
                try:
                    url = self.base_url + endpoint
                    
                    # Probar con headers de AJAX
                    response = self.session.get(url, timeout=8)
                    
                    if response.status_code == 200:
                        content_type = response.headers.get('content-type', '').lower()
                        
                        # Si es JSON, intentar parsearlo
                        if 'application/json' in content_type:
                            try:
                                json_data = response.json()
                                successful_calls.append({
                                    'endpoint': endpoint,
                                    'data': json_data,
                                    'type': 'json'
                                })
                            except:
                                pass
                        
                        # Si contiene datos relevantes en texto
                        elif any(term in response.text.lower() for term in ['gamma', 'delta', 'gex', 'dex', 'strike']):
                            successful_calls.append({
                                'endpoint': endpoint,
                                'data': response.text[:1000],  # Primeros 1000 caracteres
                                'type': 'html_with_data'
                            })
                    
                    time.sleep(0.3)  # Rate limiting
                    
                except Exception as e:
                    logger.debug(f"Error en endpoint {endpoint}: {e}")
                    continue
            
            # Paso 4: Intentar WebSocket si está disponible
            websocket_result = self.try_websocket_connection(ticker_upper)
            
            # Resultado final
            result = {
                'ticker': ticker_upper,
                'timestamp': datetime.now().isoformat(),
                'success': len(successful_calls) > 0,
                'spa_analysis': spa_analysis,
                'js_analysis': js_analysis,
                'successful_api_calls': successful_calls,
                'websocket_attempt': websocket_result,
                'extracted_data': {
                    'gamma_strikes': [],
                    'delta_strikes': [],
                    'gex_data': {},
                    'dex_data': {}
                }
            }
            
            # Intentar extraer datos estructurados de las llamadas exitosas
            for call in successful_calls:
                if call['type'] == 'json':
                    # Procesar datos JSON
                    data = call['data']
                    if isinstance(data, dict):
                        # Buscar estructuras que puedan contener datos de strikes
                        for key, value in data.items():
                            if 'gamma' in key.lower() or 'gex' in key.lower():
                                result['extracted_data']['gex_data'][key] = value
                            elif 'delta' in key.lower() or 'dex' in key.lower():
                                result['extracted_data']['dex_data'][key] = value
                            elif 'strike' in key.lower() and isinstance(value, list):
                                result['extracted_data']['gamma_strikes'] = value
            
            return result
            
        except Exception as e:
            logger.error(f"Error extrayendo datos reales de GexBot: {e}")
            return {
                'ticker': ticker_upper,
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }


def test_enhanced_gexbot_scraper(ticker='SPY'):
    """
    Función de prueba para el scraper mejorado
    """
    logger.info(f"Probando scraper mejorado con ticker: {ticker}")
    
    scraper = GexBotEnhancedScraper()
    result = scraper.extract_real_gexbot_data(ticker)
    
    print("=== RESULTADO DEL SCRAPER MEJORADO ===")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    
    # Mostrar resumen
    print(f"\n=== RESUMEN ===")
    print(f"Éxito: {'Sí' if result['success'] else 'No'}")
    print(f"Archivos JS analizados: {result.get('js_analysis', {}).get('analyzed_files', 0)}")
    print(f"Llamadas API exitosas: {len(result.get('successful_api_calls', []))}")
    print(f"Datos GEX encontrados: {len(result.get('extracted_data', {}).get('gex_data', {}))}")
    print(f"Datos DEX encontrados: {len(result.get('extracted_data', {}).get('dex_data', {}))}")
    
    return result


if __name__ == "__main__":
    # Ejecutar prueba
    test_enhanced_gexbot_scraper('SPY')