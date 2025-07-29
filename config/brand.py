#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Fakturnik 2.0 - Brand Colors Configuration
Official Artyz brand palette

Version: 2.0
Created: 20 lipca 2025
"""

# Artyz Official Brand Colors
ARTYZ_COLORS = {
    # Primary Green
    'green_primary': '#AFD117',      # RGB: #AFD117, CMYK: #A9C81E
    'green_primary_cmyk': '#A9C81E',
    
    # Dark Green  
    'green_dark': '#143134',         # RGB: #143134, CMYK: #153235
    'green_dark_cmyk': '#153235',
    
    # Light Purple
    'purple_light': '#9995FA',       # RGB: #9995FA, CMYK: #827EBA
    'purple_light_cmyk': '#827EBA',
    
    # Dark Purple
    'purple_dark': '#6563E3',        # RGB: #6563E3, CMYK: #5859A3
    'purple_dark_cmyk': '#5859A3',
    
    # Pink
    'pink': '#F4C1E9',               # RGB: #F4C1E9, CMYK: #E6B3D4
    'pink_cmyk': '#E6B3D4'
}

# CSS Variables for easy usage
CSS_VARIABLES = f"""
:root {{
    /* Artyz Brand Colors */
    --artyz-green-primary: {ARTYZ_COLORS['green_primary']};
    --artyz-green-dark: {ARTYZ_COLORS['green_dark']};
    --artyz-purple-light: {ARTYZ_COLORS['purple_light']};
    --artyz-purple-dark: {ARTYZ_COLORS['purple_dark']};
    --artyz-pink: {ARTYZ_COLORS['pink']};
    
    /* Functional Colors */
    --primary-color: #ffffff;                /* Biel jako główny */
    --primary-accent: var(--artyz-green-primary);  /* Zielony jako akcent */
    --primary-dark: var(--artyz-green-dark);       /* Ciemny zielony */
    --accent-color: var(--artyz-purple-light);
    --accent-dark: var(--artyz-purple-dark);
    --highlight-color: var(--artyz-pink);
    
    /* UI Colors */
    --success-color: var(--artyz-green-primary);
    --info-color: var(--artyz-purple-light);
    --warning-color: #ffc107;
    --danger-color: #dc3545;
    
    /* Gradients */
    --gradient-primary: linear-gradient(135deg, var(--artyz-green-primary) 0%, var(--artyz-green-dark) 100%);
    --gradient-accent: linear-gradient(135deg, var(--artyz-purple-light) 0%, var(--artyz-purple-dark) 100%);
    --gradient-highlight: linear-gradient(135deg, var(--artyz-pink) 0%, var(--artyz-purple-light) 100%);
    
    /* Neutral Colors */
    --white: #ffffff;
    --light-gray: #f8f9fa;
    --gray: #6c757d;
    --dark-gray: #343a40;
    --black: #000000;
}}
"""

# Bootstrap Override Colors
BOOTSTRAP_OVERRIDES = {
    'primary': ARTYZ_COLORS['green_primary'],
    'secondary': ARTYZ_COLORS['green_dark'],
    'success': ARTYZ_COLORS['green_primary'],
    'info': ARTYZ_COLORS['purple_light'],
    'warning': '#ffc107',
    'danger': '#dc3545',
    'light': '#f8f9fa',
    'dark': ARTYZ_COLORS['green_dark']
}

def get_css_variables():
    """Get CSS variables string for templates"""
    return CSS_VARIABLES

def get_gradient(type='primary'):
    """Get gradient for specific type"""
    gradients = {
        'primary': f"linear-gradient(135deg, {ARTYZ_COLORS['green_primary']} 0%, {ARTYZ_COLORS['green_dark']} 100%)",
        'accent': f"linear-gradient(135deg, {ARTYZ_COLORS['purple_light']} 0%, {ARTYZ_COLORS['purple_dark']} 100%)",
        'highlight': f"linear-gradient(135deg, {ARTYZ_COLORS['pink']} 0%, {ARTYZ_COLORS['purple_light']} 100%)"
    }
    return gradients.get(type, gradients['primary'])