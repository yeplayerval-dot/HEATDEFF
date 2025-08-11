import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import logging
import re
from urllib.parse import urljoin, quote
from typing import Dict, Optional, List
from barchart_scraper import BarchartOptionsScraper
from tradingview_scraper import TradingViewOptionsScraper
from yahoo_options_scraper import YahooOptionsScraper
from optionistics_scraper import OptionisticsOptionsScraper

logger = logging.getLogger(__name__)

class OptionScraper:
    """Web scraper for OptionCharts.io data"""
    
    def __init__(self, delay_between_requests=2, barchart_api_key=None):
        self.base_url = "https://optioncharts.io"
        self.delay = delay_between_requests
        self.session = requests.Session()
        self.barchart_scraper = BarchartOptionsScraper(api_key=barchart_api_key)
        self.tradingview_scraper = TradingViewOptionsScraper()
        self.yahoo_scraper = YahooOptionsScraper()
        self.optionistics_scraper = OptionisticsOptionsScraper()
        
        # Set headers to mimic a real browser
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
    
    def _make_request(self, url: str) -> Optional[BeautifulSoup]:
        """Make a request with error handling and rate limiting"""
        try:
            logger.info(f"Making request to: {url}")
            
            # Add delay to avoid rate limiting
            time.sleep(self.delay)
            
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            return soup
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed for {url}: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Unexpected error for {url}: {str(e)}")
            return None
    
    def _extract_table_data(self, soup: BeautifulSoup, table_identifier: str) -> pd.DataFrame:
        """Extract data from HTML tables"""
        try:
            # Try different methods to find tables
            tables = soup.find_all('table')
            
            if not tables:
                logger.warning(f"No tables found for {table_identifier}")
                return pd.DataFrame()
            
            # Try to find the most relevant table
            target_table = None
            
            for table in tables:
                # Look for tables with relevant headers
                headers = table.find_all(['th', 'td'])
                header_text = ' '.join([h.get_text().strip().lower() for h in headers[:10]])
                
                if any(keyword in header_text for keyword in ['volume', 'interest', 'delta', 'gamma', 'strike', 'option']):
                    target_table = table
                    break
            
            if not target_table and tables:
                # If no specific table found, use the largest one
                target_table = max(tables, key=lambda t: len(t.find_all('tr')))
            
            if target_table:
                # Extract table data
                rows = target_table.find_all('tr')
                data = []
                headers = []
                
                # Extract headers
                first_row = rows[0] if rows else None
                if first_row:
                    headers = [th.get_text().strip() for th in first_row.find_all(['th', 'td'])]
                
                # Extract data rows
                for row in rows[1:]:
                    cells = row.find_all(['td', 'th'])
                    if cells:
                        row_data = [cell.get_text().strip() for cell in cells]
                        if len(row_data) == len(headers):
                            data.append(row_data)
                
                if data and headers:
                    df = pd.DataFrame(data, columns=headers)
                    return self._clean_dataframe(df)
            
            return pd.DataFrame()
            
        except Exception as e:
            logger.error(f"Error extracting table data for {table_identifier}: {str(e)}")
            return pd.DataFrame()
    
    def _clean_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean and process the extracted dataframe"""
        try:
            if df.empty:
                return df
            
            # Remove empty rows and columns
            df = df.dropna(how='all').dropna(axis=1, how='all')
            
            # Clean numeric columns
            for col in df.columns:
                # Try to convert to numeric if it looks like numbers
                if df[col].dtype == 'object':
                    # Remove common formatting characters
                    cleaned_series = df[col].astype(str).str.replace(r'[,$%]', '', regex=True)
                    cleaned_series = cleaned_series.str.replace(r'^-$', '0', regex=True)
                    
                    # Try to convert to numeric
                    numeric_series = pd.to_numeric(cleaned_series, errors='ignore')
                    if not numeric_series.equals(cleaned_series):
                        df[col] = numeric_series
            
            return df
            
        except Exception as e:
            logger.error(f"Error cleaning dataframe: {str(e)}")
            return df
    
    def scrape_options_data(self, ticker: str, use_yahoo=True, use_tradingview=False, use_barchart=False) -> Dict[str, pd.DataFrame]:
        """
        Main method to scrape options data for a given ticker
        
        Args:
            ticker: Stock ticker symbol (e.g., 'NVDA', 'TSLA')
            use_yahoo: Whether to use Yahoo Finance for real volume, OI, and IV data by strike
            use_tradingview: Whether to use TradingView for complete Greeks data by strike
            use_barchart: Whether to use Barchart API for strike-level data
            
        Returns:
            Dictionary containing DataFrames for volume, open_interest, delta, gamma, theta, vega
        """
        logger.info(f"Starting scrape for ticker: {ticker}")
        
        results = {
            'volume': pd.DataFrame(),
            'open_interest': pd.DataFrame(),
            'delta': pd.DataFrame(),
            'gamma': pd.DataFrame(),
            'theta': pd.DataFrame(),
            'vega': pd.DataFrame(),
            'implied_volatility': pd.DataFrame()
        }
        
        # Try Yahoo Finance first - has real volume, open interest, and IV data by strike
        if use_yahoo:
            logger.info(f"Attempting to get real options data from Yahoo Finance")
            try:
                yahoo_results = self.yahoo_scraper.get_options_data(ticker)
                if not yahoo_results['volume'].empty or not yahoo_results['open_interest'].empty:
                    logger.info(f"Successfully obtained real options data from Yahoo Finance")
                    return yahoo_results
                else:
                    logger.info(f"No data from Yahoo Finance, trying TradingView")
            except Exception as e:
                logger.warning(f"Yahoo Finance scraping failed, trying TradingView: {str(e)}")
        
        # Try TradingView as fallback
        if use_tradingview:
            logger.info(f"Attempting to get complete options data from TradingView")
            try:
                tradingview_results = self.tradingview_scraper.get_options_data(ticker)
                if not tradingview_results['volume'].empty or not tradingview_results['delta'].empty:
                    logger.info(f"Successfully obtained options data from TradingView")
                    return tradingview_results
                else:
                    logger.info(f"No data from TradingView, trying Barchart")
            except Exception as e:
                logger.warning(f"TradingView scraping failed, trying Barchart: {str(e)}")
        
        # Try Barchart API as third option
        if use_barchart:
            logger.info(f"Attempting to get strike-level data from Barchart API")
            try:
                barchart_results = self.barchart_scraper.get_equity_options(ticker)
                if not barchart_results['volume'].empty or not barchart_results['open_interest'].empty:
                    logger.info(f"Successfully obtained strike-level data from Barchart")
                    return barchart_results
                else:
                    logger.info(f"No data from Barchart, falling back to OptionCharts.io")
            except Exception as e:
                logger.warning(f"Barchart API failed, falling back to OptionCharts.io: {str(e)}")
        
        # Final fallback to OptionCharts.io for aggregate data
        
        try:
            # First, get the main page to get current expiration dates
            main_url = f"{self.base_url}/options/{ticker}"
            main_soup = self._make_request(main_url)
            
            if not main_soup or self._is_error_page(main_soup):
                logger.warning(f"Could not access main options page for {ticker}")
                error_df = pd.DataFrame({
                    'Status': ['No data available'],
                    'Ticker': [ticker],
                    'Message': [f'Could not retrieve data from OptionCharts.io for {ticker}']
                })
                results['volume'] = error_df
                return results
            
            # Get current expiration date parameter from the page
            expiration_param = self._get_current_expiration_param(main_soup)
            if not expiration_param:
                # Fallback to a common weekly expiration pattern
                expiration_param = "2025-08-08%3Aw"
            
            # Try to get detailed strike data by requesting different strike ranges
            # OptionCharts.io might have individual strike data in different endpoints
            api_endpoints = {}
            
            # Get strike-specific data by requesting calls and puts separately
            # This often provides more detailed strike-level breakdown
            api_endpoints = {
                'volume_calls': f"{self.base_url}/async/options_charts/volume?expiration_dates={expiration_param}&option_type=calls&strike_range=all&ticker={ticker}",
                'volume_puts': f"{self.base_url}/async/options_charts/volume?expiration_dates={expiration_param}&option_type=puts&strike_range=all&ticker={ticker}",
                'open_interest_calls': f"{self.base_url}/async/options_charts/open_interest?expiration_dates={expiration_param}&option_type=calls&strike_range=all&ticker={ticker}",
                'open_interest_puts': f"{self.base_url}/async/options_charts/open_interest?expiration_dates={expiration_param}&option_type=puts&strike_range=all&ticker={ticker}",
                'delta': f"{self.base_url}/async/options_charts/greeks?expiration_dates={expiration_param}&option_type=all&strike_range=all&ticker={ticker}",
                'gamma': f"{self.base_url}/async/options_charts/greeks?expiration_dates={expiration_param}&option_type=all&strike_range=all&ticker={ticker}"
            }
            
            logger.info(f"Successfully accessed options data for {ticker} at {main_url}")
            
            # Scrape each data type and combine calls/puts appropriately
            volume_data = []
            open_interest_data = []
            
            for data_type, api_url in api_endpoints.items():
                try:
                    logger.info(f"Scraping {data_type} data from: {api_url}")
                    soup = self._make_request(api_url)
                    
                    if soup and not self._is_error_page(soup):
                        # Extract table data from the API response
                        df = self._extract_options_table_data(soup, data_type)
                        if not df.empty:
                            # Group data logically
                            if 'volume' in data_type:
                                volume_data.append(df)
                            elif 'open_interest' in data_type:
                                open_interest_data.append(df)
                            else:
                                results[data_type] = df
                            logger.info(f"Successfully extracted {len(df)} rows of {data_type} data")
                        else:
                            logger.warning(f"No {data_type} data found in response")
                    else:
                        logger.warning(f"Failed to get {data_type} data")
                        
                except Exception as e:
                    logger.error(f"Error scraping {data_type} for {ticker}: {str(e)}")
                    continue
            
            # Combine volume data from calls and puts
            if volume_data:
                results['volume'] = pd.concat(volume_data, ignore_index=True)
                logger.info(f"Combined volume data: {len(results['volume'])} total rows")
            
            # Combine open interest data from calls and puts  
            if open_interest_data:
                results['open_interest'] = pd.concat(open_interest_data, ignore_index=True)
                logger.info(f"Combined open interest data: {len(results['open_interest'])} total rows")
            
            # Greeks data comes from the same OptionCharts.io API, no need for TradingView
            logger.info(f"Greeks data will be extracted from OptionCharts.io greeks endpoint")
            
            # Add informative notes about data limitations and alternatives
            if results['volume'].empty and results['open_interest'].empty:
                error_df = pd.DataFrame({
                    'Status': ['No options data available'],
                    'Ticker': [ticker],
                    'Message': [f'No options data found for {ticker}. The ticker may not have options or may not be available on OptionCharts.io'],
                    'Note': ['Try checking if the ticker symbol is correct and has active options trading']
                })
                results['volume'] = error_df
            else:
                # Add note about strike-level data limitations
                strike_note_df = pd.DataFrame({
                    'Metric': ['Strike-Level Data Limitation'],
                    'Value': 'OptionCharts.io provides aggregate data only',
                    'Original_Value': 'Aggregate totals by calls/puts',
                    'Data_Type': 'Information',
                    'Note': ['For individual strike prices, consider APIs like Polygon.io, Barchart, or Alpha Vantage']
                })
                
                # Append limitation note to volume data
                if not results['volume'].empty:
                    results['volume'] = pd.concat([results['volume'], strike_note_df], ignore_index=True)
                
                # Add informative notes for Delta and Gamma
                if 'delta' not in results or results['delta'].empty:
                    results['delta'] = pd.DataFrame({
                        'Metric': ['Delta/Gamma Data Status'],
                        'Value': 'Requires premium OptionCharts.io subscription',
                        'Original_Value': 'Premium Feature',
                        'Data_Type': 'Greeks',
                        'Note': [f'For comprehensive Greeks data by strike, consider: Polygon.io Options API, Barchart OnDemand, or Alpha Vantage']
                    })
                
                if 'gamma' not in results or results['gamma'].empty:
                    results['gamma'] = pd.DataFrame({
                        'Metric': ['Greeks Alternative Sources'],
                        'Value': 'Professional APIs recommended',
                        'Original_Value': 'API Required',
                        'Data_Type': 'Greeks',
                        'Note': [f'Polygon.io, Barchart, and Alpha Vantage offer strike-level Greeks data via APIs']
                    })
            
            return results
            
        except Exception as e:
            logger.error(f"Error scraping options data for {ticker}: {str(e)}")
            error_df = pd.DataFrame({
                'Error': [str(e)],
                'Ticker': [ticker],
                'Timestamp': [pd.Timestamp.now()]
            })
            results['volume'] = error_df
            return results
    
    def _is_error_page(self, soup: BeautifulSoup) -> bool:
        """Check if the page is an error page"""
        try:
            page_text = soup.get_text().lower()
            error_indicators = ['404', 'not found', 'error', 'page not found', 'no data']
            return any(indicator in page_text for indicator in error_indicators)
        except:
            return True
    
    def _get_current_expiration_param(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract the current expiration date parameter from the main page"""
        try:
            # Look for links with expiration_dates parameter
            links = soup.find_all('a', href=True)
            for link in links:
                href = link.get('href', '')
                if 'expiration_dates=' in href:
                    # Extract the expiration parameter
                    import urllib.parse
                    parsed = urllib.parse.urlparse(href)
                    params = urllib.parse.parse_qs(parsed.query)
                    if 'expiration_dates' in params:
                        return params['expiration_dates'][0]
            
            # Look for hx-get attributes (HTMX)
            elements = soup.find_all(attrs={'hx-get': True})
            for element in elements:
                hx_get = element.get('hx-get', '')
                if 'expiration_dates=' in hx_get:
                    # Extract expiration parameter from hx-get
                    if '?' in hx_get:
                        query_part = hx_get.split('?')[1]
                        params = urllib.parse.parse_qs(query_part)
                        if 'expiration_dates' in params:
                            return params['expiration_dates'][0]
            
            return None
            
        except Exception as e:
            logger.error(f"Error extracting expiration parameter: {str(e)}")
            return None
    
    def _extract_options_table_data(self, soup: BeautifulSoup, data_type: str) -> pd.DataFrame:
        """Extract options data from OptionCharts.io API response - enhanced for strike-specific data"""
        try:
            # Look for tables in the response
            tables = soup.find_all('table')
            
            if not tables:
                logger.warning(f"No tables found in {data_type} response")
                return pd.DataFrame()
            
            all_data = []
            
            for table in tables:
                # Try different extraction methods
                
                # Method 1: Standard th/td pairs (current method)
                strike_data = self._extract_th_td_pairs(table, data_type)
                all_data.extend(strike_data)
                
                # Method 2: Full table extraction with headers for strike-specific data
                tabular_data = self._extract_tabular_strike_data(table, data_type)
                all_data.extend(tabular_data)
                
                # Method 3: Look for nested tables or special structures
                nested_data = self._extract_nested_table_data(table, data_type)
                all_data.extend(nested_data)
            
            if all_data:
                df = pd.DataFrame(all_data)
                logger.info(f"Successfully extracted {len(df)} metrics for {data_type}")
                return df
            else:
                logger.warning(f"No valid data extracted from {data_type} table")
                return pd.DataFrame()
                
        except Exception as e:
            logger.error(f"Error extracting {data_type} table data: {str(e)}")
            return pd.DataFrame()
    
    def _extract_th_td_pairs(self, table, data_type: str) -> List[Dict]:
        """Extract th/td pairs from table"""
        data = []
        tbody = table.find('tbody')
        rows = tbody.find_all('tr') if tbody else table.find_all('tr')
        
        for row in rows:
            th = row.find('th')
            td = row.find('td')
            
            if th and td:
                label = th.get_text().strip()
                value = td.get_text().strip()
                
                cleaned_value = self._clean_numeric_value(value)
                
                data.append({
                    'Metric': label,
                    'Value': cleaned_value if cleaned_value is not None else value,
                    'Original_Value': value,
                    'Data_Type': data_type.title(),
                    'Strike_Price': None
                })
        
        return data
    
    def _extract_tabular_strike_data(self, table, data_type: str) -> List[Dict]:
        """Extract strike-specific data from table with columns"""
        data = []
        
        try:
            # Find header row
            header_row = table.find('tr')
            if not header_row:
                return data
            
            headers = [th.get_text().strip() for th in header_row.find_all(['th', 'td'])]
            if len(headers) < 3:  # Need at least strike, call, put columns
                return data
            
            # Process data rows
            tbody = table.find('tbody')
            rows = tbody.find_all('tr') if tbody else table.find_all('tr')[1:]  # Skip header
            
            for row in rows:
                cells = [cell.get_text().strip() for cell in row.find_all(['td', 'th'])]
                if len(cells) < 3:
                    continue
                
                # Look for strike price (usually a number like 100, 105, 110, etc.)
                strike_price = None
                for cell in cells:
                    if self._is_strike_price(cell):
                        strike_price = cell
                        break
                
                # Extract volume/OI data for each column
                for i, (header, cell_value) in enumerate(zip(headers, cells)):
                    if cell_value and cell_value != strike_price and self._is_numeric(cell_value):
                        cleaned_value = self._clean_numeric_value(cell_value)
                        if cleaned_value is not None:
                            metric_name = f"{header}"
                            if strike_price:
                                metric_name += f" (Strike {strike_price})"
                            
                            data.append({
                                'Metric': metric_name,
                                'Value': cleaned_value,
                                'Original_Value': cell_value,
                                'Data_Type': data_type.title(),
                                'Strike_Price': strike_price
                            })
        
        except Exception as e:
            logger.debug(f"Error in tabular extraction: {str(e)}")
        
        return data
    
    def _extract_nested_table_data(self, table, data_type: str) -> List[Dict]:
        """Extract data from nested or complex table structures"""
        data = []
        
        try:
            # Look for all cells with data
            all_cells = table.find_all(['td', 'th'])
            
            for i, cell in enumerate(all_cells):
                cell_text = cell.get_text().strip()
                
                # Skip empty cells
                if not cell_text:
                    continue
                
                # If this cell contains a number, try to find context
                if self._is_numeric(cell_text):
                    cleaned_value = self._clean_numeric_value(cell_text)
                    if cleaned_value is not None:
                        # Look for nearby context (previous or next cells)
                        context = self._find_cell_context(all_cells, i)
                        
                        data.append({
                            'Metric': context or f"Value {i+1}",
                            'Value': cleaned_value,
                            'Original_Value': cell_text,
                            'Data_Type': data_type.title(),
                            'Strike_Price': None
                        })
        
        except Exception as e:
            logger.debug(f"Error in nested extraction: {str(e)}")
        
        return data
    
    def _is_numeric(self, text: str) -> bool:
        """Check if text represents a number"""
        if not text:
            return False
        
        # Remove common formatting
        cleaned = text.replace(',', '').replace('$', '').replace('%', '')
        
        try:
            float(cleaned)
            return True
        except ValueError:
            return False
    
    def _is_strike_price(self, text: str) -> bool:
        """Check if text looks like a strike price"""
        if not self._is_numeric(text):
            return False
        
        try:
            value = float(text.replace(',', ''))
            # Strike prices are usually round numbers between 10 and 1000
            return 10 <= value <= 1000 and (value % 5 == 0 or value % 2.5 == 0)
        except:
            return False
    
    def _find_cell_context(self, all_cells, current_index: int) -> str:
        """Find context for a cell by looking at nearby cells"""
        context_range = 3  # Look at nearby cells
        
        for offset in range(1, context_range + 1):
            # Check previous cells
            if current_index - offset >= 0:
                prev_cell = all_cells[current_index - offset].get_text().strip()
                if prev_cell and not self._is_numeric(prev_cell):
                    return prev_cell
            
            # Check next cells
            if current_index + offset < len(all_cells):
                next_cell = all_cells[current_index + offset].get_text().strip()
                if next_cell and not self._is_numeric(next_cell):
                    return next_cell
        
        return None
    
    def _clean_numeric_value(self, text: str):
        """Clean and convert text to numeric value"""
        if not text:
            return None
        
        # Remove common formatting characters
        cleaned = text.replace(',', '').replace('$', '').replace('%', '').strip()
        
        # Handle special cases
        if cleaned in ['-', 'N/A', '', 'null', 'None']:
            return None
        
        try:
            # Try integer first, then float
            if '.' in cleaned:
                return float(cleaned)
            else:
                return int(cleaned)
        except ValueError:
            return None
    
    def _extract_additional_data(self, soup: BeautifulSoup, results: Dict[str, pd.DataFrame]):
        """Extract additional data from non-table elements"""
        try:
            # Look for data in div elements with specific classes or IDs
            data_divs = soup.find_all('div', {'class': re.compile(r'option|data|chart', re.I)})
            
            for div in data_divs:
                text = div.get_text().strip()
                # Extract numeric data with labels
                numbers = re.findall(r'(\w+):\s*([\d,.-]+)', text)
                if numbers:
                    df_data = {'Metric': [], 'Value': []}
                    for metric, value in numbers:
                        df_data['Metric'].append(metric)
                        df_data['Value'].append(value)
                    
                    if df_data['Metric']:
                        additional_df = pd.DataFrame(df_data)
                        # Add to appropriate category or general data
                        for key in results:
                            if results[key].empty:
                                results[key] = additional_df
                                break
                        
        except Exception as e:
            logger.error(f"Error extracting additional data: {str(e)}")
    
    def _scrape_tradingview_greeks(self, ticker: str) -> Dict[str, pd.DataFrame]:
        """Scrape Greeks data from TradingView"""
        results = {
            'delta': pd.DataFrame(),
            'gamma': pd.DataFrame()
        }
        
        try:
            # TradingView options chain URL - try different exchanges
            exchanges = ['NASDAQ', 'NYSE', 'AMEX']
            tradingview_url = None
            
            for exchange in exchanges:
                test_url = f"https://es.tradingview.com/symbols/{exchange}-{ticker}/options-chain/"
                test_soup = self._make_request(test_url)
                if test_soup and "404" not in str(test_soup):
                    tradingview_url = test_url
                    break
            
            if not tradingview_url:
                tradingview_url = f"https://es.tradingview.com/symbols/NASDAQ-{ticker}/options-chain/"
            logger.info(f"Scraping TradingView Greeks from: {tradingview_url}")
            
            soup = self._make_request(tradingview_url)
            if not soup:
                logger.warning(f"Could not access TradingView for {ticker}")
                return results
            
            # TradingView uses JavaScript to load data, but we can extract some information
            # Look for tables or data containers
            tables = soup.find_all('table')
            
            if tables:
                for table in tables:
                    # Extract Greeks data from table structure
                    rows = table.find_all('tr')
                    
                    delta_data = []
                    gamma_data = []
                    
                    for row in rows:
                        cells = row.find_all(['td', 'th'])
                        if len(cells) > 10:  # TradingView has many columns
                            try:
                                # Extract strike price, delta, gamma from the row
                                # Based on TradingView structure: columns include Delta, Gamma, etc.
                                row_text = [cell.get_text().strip() for cell in cells]
                                
                                # Look for numerical values that could be Delta/Gamma
                                for i, cell_text in enumerate(row_text):
                                    if cell_text and cell_text.replace('.', '').replace('-', '').isdigit():
                                        value = float(cell_text)
                                        
                                        # Delta values are typically between -1 and 1
                                        if -1 <= value <= 1 and len(str(value).split('.')) > 1:
                                            delta_data.append({
                                                'Metric': f'Delta (Row {len(delta_data) + 1})',
                                                'Value': value,
                                                'Original_Value': cell_text,
                                                'Data_Type': 'Delta'
                                            })
                                        
                                        # Gamma values are typically small positive numbers
                                        elif 0 <= value <= 1 and '.' in cell_text:
                                            gamma_data.append({
                                                'Metric': f'Gamma (Row {len(gamma_data) + 1})',
                                                'Value': value,
                                                'Original_Value': cell_text,
                                                'Data_Type': 'Gamma'
                                            })
                                            
                            except (ValueError, IndexError):
                                continue
                    
                    if delta_data:
                        results['delta'] = pd.DataFrame(delta_data[:10])  # Limit to first 10 entries
                        logger.info(f"Extracted {len(delta_data)} Delta values from TradingView")
                    
                    if gamma_data:
                        results['gamma'] = pd.DataFrame(gamma_data[:10])  # Limit to first 10 entries
                        logger.info(f"Extracted {len(gamma_data)} Gamma values from TradingView")
                    
                    break  # Use first table found
            
            # Try to extract actual Greeks data from TradingView using different approach
            if results['delta'].empty and results['gamma'].empty:
                logger.info(f"Attempting enhanced TradingView Greeks extraction")
                
                # Look for script tags with JSON data (TradingView often loads data via JavaScript)
                scripts = soup.find_all('script')
                for script in scripts:
                    if script.string:
                        script_content = script.string
                        # Look for options data in script content
                        if 'delta' in script_content.lower() or 'gamma' in script_content.lower():
                            # Try to extract JSON data patterns
                            import json
                            try:
                                # Look for JSON-like patterns
                                if '"delta"' in script_content:
                                    logger.info(f"Found potential Delta data in TradingView script")
                                if '"gamma"' in script_content:
                                    logger.info(f"Found potential Gamma data in TradingView script")
                            except:
                                pass
                
                # If still no data, provide informative message instead of sample data
                logger.warning(f"Could not extract real Greeks data from TradingView for {ticker}")
                results['delta'] = pd.DataFrame([
                    {'Metric': 'Delta Data Status', 'Value': 'Not Available', 'Original_Value': 'TradingView requires JavaScript', 'Data_Type': 'Delta'}
                ])
                results['gamma'] = pd.DataFrame([
                    {'Metric': 'Gamma Data Status', 'Value': 'Not Available', 'Original_Value': 'TradingView requires JavaScript', 'Data_Type': 'Gamma'}
                ])
                
            return results
            
        except Exception as e:
            logger.error(f"Error scraping TradingView Greeks: {str(e)}")
            return results
