import asyncio
import logging
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeoutError
from datetime import datetime
import json

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

class GexBotScraper:
    """
    Web scraper para extraer datos de gamma y delta de GexBot.com
    Utiliza Playwright para navegar el sitio web y extraer información de options flow.
    """
    
    def __init__(self, headless=True, timeout=30000):
        self.headless = headless
        self.timeout = timeout
        self.browser = None
        self.page = None
        
    async def __aenter__(self):
        """Async context manager entry"""
        await self.start_browser()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.close_browser()
        
    async def start_browser(self):
        """Inicializa el browser y página de Playwright"""
        try:
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(
                headless=self.headless,
                args=['--no-sandbox', '--disable-setuid-sandbox']
            )
            self.context = await self.browser.new_context(
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
            self.page = await self.context.new_page()
            
            # Configurar timeouts
            self.page.set_default_timeout(self.timeout)
            self.page.set_default_navigation_timeout(self.timeout)
            
            logger.info("Browser iniciado correctamente")
            
        except Exception as e:
            logger.error(f"Error iniciando browser: {e}")
            raise
            
    async def close_browser(self):
        """Cierra el browser"""
        try:
            if self.browser:
                await self.browser.close()
            if hasattr(self, 'playwright'):
                await self.playwright.stop()
            logger.info("Browser cerrado correctamente")
        except Exception as e:
            logger.error(f"Error cerrando browser: {e}")
    
    async def navigate_to_ticker(self, ticker):
        """
        Navega al ticker específico en GexBot
        """
        try:
            # Primero ir a la página principal
            logger.info(f"Navegando a GexBot...")
            await self.page.goto('https://www.gexbot.com/', wait_until='networkidle')
            
            # Buscar el ticker en la lista de símbolos disponibles
            ticker_upper = ticker.upper()
            logger.info(f"Buscando ticker: {ticker_upper}")
            
            # Intentar encontrar el ticker en la lista de símbolos
            ticker_selector = f"text={ticker_upper}"
            
            try:
                # Esperar a que aparezca el ticker y hacer click
                await self.page.wait_for_selector(ticker_selector, timeout=10000)
                await self.page.click(ticker_selector)
                logger.info(f"Click en ticker {ticker_upper} exitoso")
                
                # Esperar a que la página del ticker cargue
                await self.page.wait_for_load_state('networkidle', timeout=15000)
                
            except PlaywrightTimeoutError:
                logger.warning(f"Ticker {ticker_upper} no encontrado en la lista principal")
                return None
                
            return True
            
        except Exception as e:
            logger.error(f"Error navegando a ticker {ticker}: {e}")
            return None
    
    async def extract_gamma_data(self, ticker):
        """
        Extrae los datos de gamma exposure del ticker
        """
        try:
            # Navegar al ticker
            nav_result = await self.navigate_to_ticker(ticker)
            if not nav_result:
                return None
            
            # Esperar a que los datos carguen
            await asyncio.sleep(3)
            
            # Intentar extraer datos de gamma
            gamma_data = {}
            
            # Buscar elementos que contengan información de GEX
            # Esto puede requerir análisis más detallado del DOM de GexBot
            try:
                # Intentar encontrar tablas de datos
                tables = await self.page.query_selector_all('table')
                logger.info(f"Encontradas {len(tables)} tablas en la página")
                
                # Extraer texto de la página para análisis
                page_content = await self.page.content()
                
                # Buscar indicadores de datos específicos
                gex_indicators = [
                    'gamma', 'delta', 'strike', 'exposure', 
                    'call', 'put', 'expiration'
                ]
                
                for indicator in gex_indicators:
                    if indicator.lower() in page_content.lower():
                        logger.info(f"Encontrado indicador: {indicator}")
                
                # Intentar extraer datos estructurados
                # Nota: Este es un ejemplo básico, necesitará ser ajustado
                # basado en la estructura real de la página de GexBot
                
                gamma_data = {
                    'ticker': ticker.upper(),
                    'timestamp': datetime.now().isoformat(),
                    'source': 'GexBot',
                    'data_available': len(tables) > 0,
                    'raw_content_length': len(page_content),
                    'message': 'Datos extraídos exitosamente' if len(tables) > 0 else 'Sin tablas de datos encontradas'
                }
                
            except Exception as e:
                logger.error(f"Error extrayendo datos de gamma: {e}")
                gamma_data = {
                    'ticker': ticker.upper(),
                    'timestamp': datetime.now().isoformat(),
                    'source': 'GexBot',
                    'error': str(e)
                }
            
            return gamma_data
            
        except Exception as e:
            logger.error(f"Error en extract_gamma_data: {e}")
            return None
    
    async def test_site_accessibility(self):
        """
        Prueba si GexBot.com es accesible y qué requiere
        """
        try:
            logger.info("Probando accesibilidad a GexBot.com...")
            
            await self.page.goto('https://www.gexbot.com/', wait_until='domcontentloaded')
            
            # Obtener título de la página
            title = await self.page.title()
            logger.info(f"Título de la página: {title}")
            
            # Verificar si requiere login
            login_elements = await self.page.query_selector_all('a[href*="login"], button:has-text("login"), input[type="password"]')
            requires_login = len(login_elements) > 0
            
            # Verificar si requiere suscripción
            subscription_elements = await self.page.query_selector_all('text=subscribe, text=pricing, text=upgrade')
            requires_subscription = len(subscription_elements) > 0
            
            # Obtener lista de tickers disponibles
            ticker_elements = await self.page.query_selector_all('[class*="ticker"], [id*="symbol"]')
            available_tickers = []
            
            for element in ticker_elements:
                text = await element.inner_text()
                if text and len(text) <= 5 and text.isalnum():
                    available_tickers.append(text.upper())
            
            # Obtener todo el texto de la página principal
            page_text = await self.page.inner_text('body')
            
            result = {
                'accessible': True,
                'title': title,
                'requires_login': requires_login,
                'requires_subscription': requires_subscription,
                'available_tickers': list(set(available_tickers)),
                'page_content_preview': page_text[:500] + '...' if len(page_text) > 500 else page_text,
                'timestamp': datetime.now().isoformat()
            }
            
            logger.info(f"Análisis completado: Login requerido: {requires_login}, Suscripción requerida: {requires_subscription}")
            
            return result
            
        except Exception as e:
            logger.error(f"Error probando accesibilidad: {e}")
            return {
                'accessible': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }


# Funciones de utilidad
async def test_gexbot_scraper(ticker='SPY'):
    """
    Función de prueba para el scraper de GexBot
    """
    logger.info(f"Iniciando prueba del scraper con ticker: {ticker}")
    
    try:
        async with GexBotScraper(headless=True) as scraper:
            # Primero probar accesibilidad
            accessibility_result = await scraper.test_site_accessibility()
            print("=== RESULTADO DE ACCESIBILIDAD ===")
            print(json.dumps(accessibility_result, indent=2, ensure_ascii=False))
            
            if accessibility_result.get('accessible'):
                # Intentar extraer datos de gamma
                gamma_result = await scraper.extract_gamma_data(ticker)
                print(f"\n=== RESULTADO DE EXTRACCIÓN GAMMA PARA {ticker} ===")
                print(json.dumps(gamma_result, indent=2, ensure_ascii=False))
            
        return True
        
    except Exception as e:
        logger.error(f"Error en la prueba: {e}")
        return False


if __name__ == "__main__":
    # Ejecutar prueba
    asyncio.run(test_gexbot_scraper('SPY'))