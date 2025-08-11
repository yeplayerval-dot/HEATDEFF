"""
Color scheme utilities for professional options data visualization
Implements comprehensive 29-color gradient scheme as requested by user
"""

def get_gev_dev_professional_color_scheme(value: float) -> tuple:
    """
    Get background color and text color for GEV/DEV professional values
    Based on user-specified gradient scheme with exact ranges and colors
    
    Args:
        value: The numeric value to color-code
        
    Returns:
        tuple: (background_color, text_color)
    """
    
    # Convert to numeric if needed
    try:
        val = float(value)
    except (ValueError, TypeError):
        val = 0.0
    
    # Use the same color scheme as GEX/DEX professional for consistency
    if val <= -10000000:  # ≤ -10M
        return '#2B004D', 'white'  # Violeta muy oscuro
    elif val <= -8000000:  # -10M to -8M
        return '#3A0066', 'white'  # Violeta oscuro
    elif val <= -6000000:  # -8M to -6M
        return '#4B0082', 'white'  # Violeta intenso
    elif val <= -4000000:  # -6M to -4M
        return '#6A0DAD', 'white'  # Violeta medio
    elif val <= -2500000:  # -4M to -2.5M
        return '#7B1FA2', 'white'  # Violeta medio claro
    elif val <= -1500000:  # -2.5M to -1.5M
        return '#9C27B0', 'white'  # Violeta claro
    elif val <= -1000000:  # -1.5M to -1M
        return '#660000', 'white'  # Rojo muy oscuro
    elif val <= -750000:   # -1M to -750k
        return '#800000', 'white'  # Rojo oscuro
    elif val <= -500000:   # -750k to -500k
        return '#990000', 'white'  # Rojo fuerte
    elif val <= -350000:   # -500k to -350k
        return '#B22222', 'white'  # Rojo medio
    elif val <= -250000:   # -350k to -250k
        return '#CC3333', 'white'  # Rojo claro
    elif val <= -150000:   # -250k to -150k
        return '#E06666', 'white'  # Rojo muy claro
    elif val <= -50000:    # -150k to -50k
        return '#FFFFFF', 'black'  # Blanco
    elif val < 0:          # -50k to 0
        return '#FFFFFF', 'black'  # Blanco
    elif val <= 100000:    # 0 to +100k
        return '#FFFFCC', 'black'  # Amarillo muy claro
    elif val <= 250000:    # +100k to +250k
        return '#FFFF99', 'black'  # Amarillo claro
    elif val <= 500000:    # +250k to +500k
        return '#FFFF66', 'black'  # Amarillo medio
    elif val <= 750000:    # +500k to +750k
        return '#CCFFB3', 'black'  # Verde muy claro
    elif val <= 1000000:   # +750k to +1M
        return '#99FF99', 'black'  # Verde claro
    elif val <= 2500000:   # +1M to +2.5M
        return '#66FF66', 'black'  # Verde medio
    elif val <= 5000000:   # +2.5M to +5M
        return '#33CC33', 'black'  # Verde fuerte
    elif val <= 7500000:   # +5M to +7.5M
        return '#009900', 'white'  # Verde oscuro
    elif val <= 10000000:  # +7.5M to +10M
        return '#006600', 'white'  # Verde muy oscuro
    elif val <= 25000000:  # +10M to +25M
        return '#B3E0FF', 'black'  # Azul muy claro
    elif val <= 50000000:  # +25M to +50M
        return '#80CFFF', 'black'  # Azul claro
    elif val <= 100000000: # +50M to +100M
        return '#4DB8FF', 'black'  # Azul medio
    elif val <= 250000000: # +100M to +250M
        return '#1A8CFF', 'white'  # Azul intenso
    elif val <= 500000000: # +250M to +500M
        return '#0066CC', 'white'  # Azul fuerte
    elif val <= 750000000: # +500M to +750M
        return '#004C99', 'white'  # Azul muy fuerte
    elif val <= 1000000000: # +750M to +1B
        return '#003366', 'white'  # Azul muy oscuro
    elif val <= 3000000000: # +1B to +3B
        return '#001F4D', 'white'  # Azul profundo
    elif val <= 5000000000: # +3B to +5B
        return '#000D1A', 'white'  # Azul casi negro
    else:                   # ≥ 5B
        return '#000000', 'white'  # Negro absoluto

def get_professional_color_scheme(value: float) -> tuple:
    """
    Get background color and text color for a professional value based on user-specified gradient scheme
    
    Args:
        value: The numeric value to color-code
        
    Returns:
        tuple: (background_color, text_color)
    """
    
    # Convert to numeric if needed
    try:
        val = float(value)
    except (ValueError, TypeError):
        val = 0.0
    
    # User-specified color scheme with exact ranges and colors
    if val <= -10000000:  # ≤ -10M
        return '#2B004D', 'white'  # Violeta muy oscuro
    elif val <= -8000000:  # -10M to -8M
        return '#3A0066', 'white'  # Violeta oscuro
    elif val <= -6000000:  # -8M to -6M
        return '#4B0082', 'white'  # Violeta intenso
    elif val <= -4000000:  # -6M to -4M
        return '#6A0DAD', 'white'  # Violeta medio
    elif val <= -2500000:  # -4M to -2.5M
        return '#7B1FA2', 'white'  # Violeta medio claro
    elif val <= -1500000:  # -2.5M to -1.5M
        return '#9C27B0', 'white'  # Violeta claro
    elif val <= -1000000:  # -1.5M to -1M
        return '#660000', 'white'  # Rojo muy oscuro
    elif val <= -750000:   # -1M to -750k
        return '#800000', 'white'  # Rojo oscuro
    elif val <= -500000:   # -750k to -500k
        return '#990000', 'white'  # Rojo fuerte
    elif val <= -350000:   # -500k to -350k
        return '#B22222', 'white'  # Rojo medio
    elif val <= -250000:   # -350k to -250k
        return '#CC3333', 'white'  # Rojo claro
    elif val <= -150000:   # -250k to -150k
        return '#E06666', 'white'  # Rojo muy claro
    elif val <= -50000:    # -150k to -50k
        return '#FFFFFF', 'black'  # Blanco
    elif val < 0:          # -50k to 0
        return '#FFFFFF', 'black'  # Blanco
    elif val <= 100000:    # 0 to +100k
        return '#FFFFCC', 'black'  # Amarillo muy claro
    elif val <= 250000:    # +100k to +250k
        return '#FFFF99', 'black'  # Amarillo claro
    elif val <= 500000:    # +250k to +500k
        return '#FFFF66', 'black'  # Amarillo medio
    elif val <= 750000:    # +500k to +750k
        return '#CCFFB3', 'black'  # Verde muy claro
    elif val <= 1000000:   # +750k to +1M
        return '#99FF99', 'black'  # Verde claro
    elif val <= 2500000:   # +1M to +2.5M
        return '#66FF66', 'black'  # Verde medio
    elif val <= 5000000:   # +2.5M to +5M
        return '#33CC33', 'black'  # Verde fuerte
    elif val <= 7500000:   # +5M to +7.5M
        return '#009900', 'white'  # Verde oscuro
    elif val <= 10000000:  # +7.5M to +10M
        return '#006600', 'white'  # Verde muy oscuro
    elif val <= 25000000:  # +10M to +25M
        return '#B3E0FF', 'black'  # Azul muy claro
    elif val <= 50000000:  # +25M to +50M
        return '#80CFFF', 'black'  # Azul claro
    elif val <= 100000000: # +50M to +100M
        return '#4DB8FF', 'black'  # Azul medio
    elif val <= 250000000: # +100M to +250M
        return '#1A8CFF', 'white'  # Azul intenso
    elif val <= 500000000: # +250M to +500M
        return '#0066CC', 'white'  # Azul fuerte
    elif val <= 750000000: # +500M to +750M
        return '#004C99', 'white'  # Azul muy fuerte
    elif val <= 1000000000: # +750M to +1B
        return '#003366', 'white'  # Azul muy oscuro
    elif val <= 3000000000: # +1B to +3B
        return '#001F4D', 'white'  # Azul profundo
    elif val <= 5000000000: # +3B to +5B
        return '#000D1A', 'white'  # Azul casi negro
    else:                   # ≥ 5B
        return '#000000', 'white'  # Negro absoluto


def get_color_legend_professional() -> str:
    """
    Generate HTML legend for the professional color scheme
    
    Returns:
        str: HTML string with color legend
    """
    
    return """
    <small class="text-muted">
        <strong>Esquema Profesional Actualizado:</strong>
        <span style="background: #2B004D; color: white; padding: 2px 4px; margin: 1px;">≤-10M</span>
        <span style="background: #3A0066; color: white; padding: 2px 4px; margin: 1px;">-8M</span>
        <span style="background: #4B0082; color: white; padding: 2px 4px; margin: 1px;">-6M</span>
        <span style="background: #6A0DAD; color: white; padding: 2px 4px; margin: 1px;">-4M</span>
        <span style="background: #7B1FA2; color: white; padding: 2px 4px; margin: 1px;">-2.5M</span>
        <span style="background: #9C27B0; color: white; padding: 2px 4px; margin: 1px;">-1.5M</span>
        <span style="background: #660000; color: white; padding: 2px 4px; margin: 1px;">-1M</span>
        <span style="background: #800000; color: white; padding: 2px 4px; margin: 1px;">-750k</span>
        <span style="background: #990000; color: white; padding: 2px 4px; margin: 1px;">-500k</span>
        <span style="background: #B22222; color: white; padding: 2px 4px; margin: 1px;">-350k</span>
        <span style="background: #CC3333; color: white; padding: 2px 4px; margin: 1px;">-250k</span>
        <span style="background: #E06666; color: white; padding: 2px 4px; margin: 1px;">-150k</span>
        <span style="background: #FFFFFF; color: black; padding: 2px 4px; margin: 1px; border: 1px solid #ccc;">-50k/0</span>
        <span style="background: #FFFFCC; color: black; padding: 2px 4px; margin: 1px;">+100k</span>
        <span style="background: #FFFF99; color: black; padding: 2px 4px; margin: 1px;">+250k</span>
        <span style="background: #FFFF66; color: black; padding: 2px 4px; margin: 1px;">+500k</span>
        <span style="background: #CCFFB3; color: black; padding: 2px 4px; margin: 1px;">+750k</span>
        <span style="background: #99FF99; color: black; padding: 2px 4px; margin: 1px;">+1M</span>
        <span style="background: #66FF66; color: black; padding: 2px 4px; margin: 1px;">+2.5M</span>
        <span style="background: #33CC33; color: black; padding: 2px 4px; margin: 1px;">+5M</span>
        <span style="background: #009900; color: white; padding: 2px 4px; margin: 1px;">+7.5M</span>
        <span style="background: #006600; color: white; padding: 2px 4px; margin: 1px;">+10M</span>
        <span style="background: #B3E0FF; color: black; padding: 2px 4px; margin: 1px;">+25M</span>
        <span style="background: #80CFFF; color: black; padding: 2px 4px; margin: 1px;">+50M</span>
        <span style="background: #4DB8FF; color: black; padding: 2px 4px; margin: 1px;">+100M</span>
        <span style="background: #1A8CFF; color: white; padding: 2px 4px; margin: 1px;">+250M</span>
        <span style="background: #0066CC; color: white; padding: 2px 4px; margin: 1px;">+500M</span>
        <span style="background: #004C99; color: white; padding: 2px 4px; margin: 1px;">+750M</span>
        <span style="background: #003366; color: white; padding: 2px 4px; margin: 1px;">+1B</span>
        <span style="background: #001F4D; color: white; padding: 2px 4px; margin: 1px;">+3B</span>
        <span style="background: #000D1A; color: white; padding: 2px 4px; margin: 1px;">+5B</span>
        <span style="background: #000000; color: white; padding: 2px 4px; margin: 1px;">≥5B</span>
    </small>
    """


def get_basic_color_scheme(value: float, metric_type: str = 'gex') -> tuple:
    """
    Get background color and text color for basic calculations (unchanged from original)
    
    Args:
        value: The numeric value to color-code
        metric_type: Type of metric ('gex', 'gev' or 'dex', 'dev')
        
    Returns:
        tuple: (background_color, text_color)
    """
    
    try:
        val = float(value)
    except (ValueError, TypeError):
        val = 0.0
    
    if metric_type.lower() in ['gex', 'gev']:
        # GEX/GEV color scheme (original)
        if val < -3000:
            return '#8B00FF', 'white'  # Violeta
        elif val < -1000:
            return '#dc3545', 'white'  # Rojo
        elif val < 0:
            return '#ff8c00', 'white'  # Naranja
        elif val <= 1000:
            return '#ffc107', 'black'  # Amarillo
        elif val <= 5000:
            return '#198754', 'white'  # Verde
        else:
            return '#0d6efd', 'white'  # Azul
    else:
        # DEX/DEV color scheme (original)
        if val <= -3000000:
            return '#8B00FF', 'white'  # Violeta
        elif val < -500000:
            return '#dc3545', 'white'  # Rojo
        elif val < 0:
            return '#ff8c00', 'white'  # Naranja
        elif val <= 500000:
            return '#ffc107', 'black'  # Amarillo
        elif val <= 3000000:
            return '#198754', 'white'  # Verde
        else:
            return '#0d6efd', 'white'  # Azul