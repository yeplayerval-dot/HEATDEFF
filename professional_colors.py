"""
Professional Color Mapping para GEX/DEX con gradiente heatmap
"""

def get_professional_color(value):
    """
    Devuelve el color hex profesional basado en el valor GEX/DEX
    Rango de colores tipo heatmap como sns.heatmap o plt.imshow
    """
    if value <= -25000000:
        return '#1a0033'  # Violeta casi negro
    elif value <= -10000000:
        return '#2a003f'  # Violeta muy oscuro
    elif value <= -5000000:
        return '#4b0082'  # Índigo profundo
    elif value <= -2000000:
        return '#6a0dad'  # Púrpura oscuro
    elif value <= -1000000:
        return '#8a2be2'  # Púrpura medio
    elif value <= -500000:
        return '#a855f7'  # Lila oscuro
    elif value <= -250000:
        return '#c084fc'  # Lila claro
    elif value <= -100000:
        return '#ddb4ff'  # Lavanda
    elif value <= -50000:
        return '#e6ccff'  # Lila pálido
    elif value <= -25000:
        return '#f3e8ff'  # Casi blanco con tinte violeta
    elif value <= -10000:
        return '#f8f0ff'  # Muy pálido violeta
    elif value <= -5000:
        return '#fcf7ff'  # Tinte lila muy leve
    elif value <= -1000:
        return '#fefbff'  # Blanco con apenas violeta
    elif value <= -500:
        return '#ffffff'  # Blanco (neutro negativo)
    elif value <= 0:
        return '#ffffff'  # Blanco (neutro)
    elif value <= 500:
        return '#f0fff4'  # Verde muy pálido
    elif value <= 1000:
        return '#dcfce7'  # Verde claro
    elif value <= 5000:
        return '#bbf7d0'  # Verde menta claro
    elif value <= 10000:
        return '#86efac'  # Verde hoja clara
    elif value <= 25000:
        return '#4ade80'  # Verde hoja
    elif value <= 50000:
        return '#22c55e'  # Verde medio
    elif value <= 100000:
        return '#16a34a'  # Verde intenso
    elif value <= 250000:
        return '#15803d'  # Verde oscuro
    elif value <= 500000:
        return '#166534'  # Verde bosque
    elif value <= 1000000:
        return '#14532d'  # Verde muy oscuro
    elif value <= 2000000:
        return '#0f3f23'  # Verde más intenso aún
    elif value <= 5000000:
        return '#0a2d19'  # Verde profundo
    elif value <= 10000000:
        return '#062010'  # Verde casi negro
    elif value <= 25000000:
        return '#021108'  # Verde negruzco
    else:  # >= 25,000,000
        return '#000a04'  # Casi negro con tinte verde

def get_professional_text_color(bg_color):
    """
    Devuelve el color de texto apropiado (blanco o negro) basado en el color de fondo
    """
    # Colores oscuros que necesitan texto blanco
    dark_colors = [
        '#1a0033', '#2a003f', '#4b0082', '#6a0dad', '#8a2be2',
        '#14532d', '#0f3f23', '#0a2d19', '#062010', '#021108', '#000a04'
    ]
    
    if bg_color in dark_colors:
        return 'white'
    else:
        return 'black'