#!/usr/bin/env python3
"""
Script de debugging para investigar las fuentes de datos de Gamma
Verifica Yahoo Finance, datos extraídos, y toda la cadena de procesamiento
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import logging

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def debug_yahoo_finance_raw_data(symbol='SPY'):
    """Investigar datos crudos de Yahoo Finance"""
    print(f"\n=== DEBUGGING YAHOO FINANCE RAW DATA FOR {symbol} ===")
    
    try:
        ticker = yf.Ticker(symbol)
        current_price = ticker.info.get('currentPrice', 0)
        print(f"Current Price: ${current_price}")
        
        # Obtener todas las fechas de vencimiento
        expirations = ticker.options
        print(f"Available expirations: {len(expirations)} dates")
        
        if expirations:
            # Tomar la primera fecha
            exp_date = expirations[0]
            print(f"\nInvestigating expiration: {exp_date}")
            
            # Obtener cadena de opciones
            opt_chain = ticker.option_chain(exp_date)
            calls = opt_chain.calls
            puts = opt_chain.puts
            
            print(f"\nCALLS DATA (first 10 rows):")
            print("Columns available:", list(calls.columns))
            
            # Filtrar strikes cerca del dinero
            atm_calls = calls[
                (calls['strike'] >= current_price - 20) & 
                (calls['strike'] <= current_price + 20)
            ].copy()
            
            print("\nATM CALLS DETAILED DATA:")
            for idx, row in atm_calls.head(10).iterrows():
                print(f"Strike {row['strike']}:")
                print(f"  Volume: {row.get('volume', 'N/A')}")
                print(f"  Open Interest: {row.get('openInterest', 'N/A')}")
                print(f"  Implied Vol: {row.get('impliedVolatility', 'N/A')}")
                print(f"  Last Price: {row.get('lastPrice', 'N/A')}")
                print(f"  Bid: {row.get('bid', 'N/A')} Ask: {row.get('ask', 'N/A')}")
                
                # VERIFICAR si Yahoo incluye Greeks
                if 'gamma' in row:
                    print(f"  Yahoo Gamma: {row['gamma']}")
                if 'delta' in row:
                    print(f"  Yahoo Delta: {row['delta']}")
                if 'theta' in row:
                    print(f"  Yahoo Theta: {row['theta']}")
                if 'vega' in row:
                    print(f"  Yahoo Vega: {row['vega']}")
                print()
            
            print(f"\nPUTS DATA (first 10 rows):")
            atm_puts = puts[
                (puts['strike'] >= current_price - 20) & 
                (puts['strike'] <= current_price + 20)
            ].copy()
            
            print("\nATM PUTS DETAILED DATA:")
            for idx, row in atm_puts.head(10).iterrows():
                print(f"Strike {row['strike']}:")
                print(f"  Volume: {row.get('volume', 'N/A')}")
                print(f"  Open Interest: {row.get('openInterest', 'N/A')}")
                print(f"  Implied Vol: {row.get('impliedVolatility', 'N/A')}")
                print(f"  Last Price: {row.get('lastPrice', 'N/A')}")
                
                # VERIFICAR si Yahoo incluye Greeks
                if 'gamma' in row:
                    print(f"  Yahoo Gamma: {row['gamma']}")
                if 'delta' in row:
                    print(f"  Yahoo Delta: {row['delta']}")
                print()
                
    except Exception as e:
        print(f"ERROR accessing Yahoo Finance: {e}")

def debug_our_gamma_extraction():
    """Debug nuestro proceso de extracción de Gamma"""
    print(f"\n=== DEBUGGING OUR GAMMA EXTRACTION PROCESS ===")
    
    import sys
    sys.path.append('/home/runner/workspace')
    from yahoo_options_scraper import YahooOptionsDataScraper
    
    scraper = YahooOptionsDataScraper()
    
    # Test con SPY
    symbol = 'SPY'
    print(f"Testing extraction for {symbol}")
    
    try:
        results = scraper.scrape_data(symbol)
        
        print(f"\nResults keys: {list(results.keys())}")
        
        if 'gamma' in results and not results['gamma'].empty:
            gamma_df = results['gamma']
            print(f"Gamma DataFrame shape: {gamma_df.shape}")
            print(f"Gamma columns: {list(gamma_df.columns)}")
            
            # Filtrar strikes cerca del precio actual
            if 'Strike' in gamma_df.columns and 'Value' in gamma_df.columns:
                atm_gamma = gamma_df[
                    (gamma_df['Strike'] >= 620) & 
                    (gamma_df['Strike'] <= 650)
                ].copy()
                
                print(f"\nATM GAMMA VALUES (Strikes 620-650):")
                for idx, row in atm_gamma.iterrows():
                    print(f"Strike {row['Strike']}: Gamma = {row['Value']:.8f}, Source = {row.get('Source', 'Unknown')}")
                    
                # Verificar si hay valores 0
                zero_gamma = atm_gamma[atm_gamma['Value'] == 0]
                if not zero_gamma.empty:
                    print(f"\n⚠️  PROBLEMA ENCONTRADO: {len(zero_gamma)} strikes con Gamma = 0")
                    print("Strikes problemáticos:", zero_gamma['Strike'].tolist())
                else:
                    print("✅ No se encontraron Gammas = 0 en rango ATM")
                    
        else:
            print("❌ No se encontraron datos de Gamma")
            
    except Exception as e:
        print(f"ERROR en extracción: {e}")

def debug_professional_calculator():
    """Debug el calculador profesional directamente"""
    print(f"\n=== DEBUGGING PROFESSIONAL CALCULATOR ===")
    
    from professional_gex_calculator import ProfessionalGEXCalculator
    import yfinance as yf
    
    calc = ProfessionalGEXCalculator()
    
    # Obtener datos reales de SPY
    ticker = yf.Ticker('SPY')
    current_price = ticker.info.get('currentPrice', 637)
    
    print(f"Testing with SPY current price: ${current_price}")
    
    # Test strikes cerca del dinero
    test_strikes = [635, 636, 637, 638, 639]
    implied_vol = 0.15  # 15% IV típica
    time_to_exp = 7/365  # 7 días
    
    print(f"\nTesting professional Gamma calculation:")
    print(f"IV: {implied_vol:.1%}, Time to expiry: {time_to_exp:.4f} years")
    
    for strike in test_strikes:
        gamma_call = calc.black_scholes_gamma(
            S=current_price, 
            K=strike, 
            T=time_to_exp, 
            r=0.05, 
            sigma=implied_vol, 
            option_type='call'
        )
        
        gamma_put = calc.black_scholes_gamma(
            S=current_price, 
            K=strike, 
            T=time_to_exp, 
            r=0.05, 
            sigma=implied_vol, 
            option_type='put'
        )
        
        print(f"Strike {strike}: Call Gamma = {gamma_call:.8f}, Put Gamma = {gamma_put:.8f}")
        
        if gamma_call == 0 or gamma_put == 0:
            print(f"  ⚠️  PROBLEMA: Gamma = 0 para strike {strike}")

def debug_data_flow_complete():
    """Debug completo del flujo de datos"""
    print(f"\n=== COMPLETE DATA FLOW DEBUG ===")
    
    # 1. Verificar Yahoo Finance raw
    debug_yahoo_finance_raw_data('SPY')
    
    # 2. Verificar nuestro extractor
    debug_our_gamma_extraction()
    
    # 3. Verificar calculador profesional
    debug_professional_calculator()

if __name__ == "__main__":
    debug_data_flow_complete()