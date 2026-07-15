import customtkinter as ctk

# Color Palette (GD Neon on Dark)
BG_DARK = '#0a0a0f'
BG_CARD = '#12121a'
BG_SECONDARY = '#1a1a2e'
BG_HOVER = '#252540'

ACCENT_CYAN = '#00d4ff'
ACCENT_MAGENTA = '#ff2d7b'
ACCENT_GREEN = '#39ff14'
ACCENT_YELLOW = '#ffd700'
ACCENT_PURPLE = '#a855f7'

TEXT_PRIMARY = '#e4e4e7'
TEXT_SECONDARY = '#71717a'
TEXT_DIM = '#3f3f46'
BORDER = '#27272a'

FONTS = {
    'heading': ('Segoe UI', 24, 'bold'),
    'subheading': ('Segoe UI', 18, 'bold'),
    'body': ('Segoe UI', 14),
    'small': ('Segoe UI', 12),
    'mono': ('Consolas', 12)
}

def apply_theme():
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")

def styled_button(parent, text, command, variant='primary', **kwargs):
    colors = {
        'primary': (ACCENT_CYAN, BG_HOVER),
        'success': (ACCENT_GREEN, BG_HOVER),
        'danger': (ACCENT_MAGENTA, BG_HOVER),
        'warning': (ACCENT_YELLOW, BG_HOVER),
        'secondary': (BG_SECONDARY, BG_HOVER)
    }
    
    fg_color, hover_color = colors.get(variant, colors['primary'])
    text_color = BG_DARK if variant != 'secondary' else TEXT_PRIMARY
    
    btn = ctk.CTkButton(
        parent, 
        text=text, 
        command=command,
        fg_color=kwargs.pop('fg_color', fg_color),
        hover_color=kwargs.pop('hover_color', hover_color),
        text_color=kwargs.pop('text_color', text_color),
        font=kwargs.pop('font', FONTS['body']),
        corner_radius=kwargs.pop('corner_radius', 6),
        **kwargs
    )
    return btn

def styled_label(parent, text, variant='primary', **kwargs):
    colors = {
        'primary': TEXT_PRIMARY,
        'secondary': TEXT_SECONDARY,
        'dim': TEXT_DIM,
        'cyan': ACCENT_CYAN,
        'green': ACCENT_GREEN,
        'magenta': ACCENT_MAGENTA,
        'yellow': ACCENT_YELLOW
    }
    
    text_color = colors.get(variant, colors['primary'])
    font = FONTS['body']
    if 'font' in kwargs:
        font = FONTS.get(kwargs.pop('font'), FONTS['body'])
        
    lbl = ctk.CTkLabel(
        parent,
        text=text,
        text_color=text_color,
        font=font,
        **kwargs
    )
    return lbl

def styled_frame(parent, variant='card', **kwargs):
    bg_color = kwargs.pop('fg_color', BG_CARD if variant == 'card' else BG_DARK)
        
    frame = ctk.CTkFrame(
        parent,
        fg_color=bg_color,
        corner_radius=kwargs.pop('corner_radius', 8),
        border_width=kwargs.pop('border_width', 1 if variant == 'card' else 0),
        border_color=kwargs.pop('border_color', BORDER),
        **kwargs
    )
    return frame
