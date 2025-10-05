"""
Theme manager for the Workflow Hunter application.
Handles loading and applying custom themes.
"""

import json
import os
from typing import Dict, Any


class ThemeManager:
    """Manages application themes"""
    
    def __init__(self, themes_dir: str = "themes"):
        self.themes_dir = themes_dir
        self.themes = {}
        self.current_theme = None
        self.load_themes()
    
    def load_themes(self):
        """Load all themes from the themes directory"""
        if not os.path.exists(self.themes_dir):
            os.makedirs(self.themes_dir)
            return
            
        for filename in os.listdir(self.themes_dir):
            if filename.endswith(".json"):
                try:
                    with open(os.path.join(self.themes_dir, filename), 'r') as f:
                        theme_data = json.load(f)
                        theme_name = theme_data.get("name", filename.replace(".json", ""))
                        self.themes[theme_name] = theme_data
                except Exception as e:
                    print(f"Error loading theme {filename}: {e}")
    
    def get_theme(self, theme_name: str) -> Dict[str, Any]:
        """Get a theme by name"""
        return self.themes.get(theme_name, {})
    
    def get_theme_names(self) -> list:
        """Get a list of all available theme names"""
        return list(self.themes.keys())
    
    def get_colors(self, theme_name: str) -> Dict[str, str]:
        """Get the color palette for a theme"""
        theme = self.themes.get(theme_name, {})
        return theme.get("colors", {})
    
    def get_fonts(self, theme_name: str) -> Dict[str, Any]:
        """Get the font settings for a theme"""
        theme = self.themes.get(theme_name, {})
        return theme.get("fonts", {})
    
    def get_effects(self, theme_name: str) -> Dict[str, Any]:
        """Get the effects settings for a theme"""
        theme = self.themes.get(theme_name, {})
        return theme.get("effects", {})
    
    def apply_theme(self, app, theme_name: str):
        """Apply a theme to the application with enhanced visual effects"""
        if theme_name not in self.themes:
            return
            
        self.current_theme = theme_name
        theme = self.themes[theme_name]
        colors = theme.get("colors", {})
        fonts = theme.get("fonts", {})
        effects = theme.get("effects", {})
        
        # Apply theme to the main application
        app.root.config(bg=colors.get("bg", "#F0F0F0"))
        
        # Apply enhanced theme to ttk widgets
        style = app.style
        style.theme_use('default')
        
        # Configure base styles with enhanced appearance
        style.configure('.', 
                       background=colors.get("bg", "#F0F0F0"), 
                       foreground=colors.get("fg", "black"), 
                       fieldbackground=colors.get("widget_bg", "white"),
                       troughcolor=colors.get("bg", "#F0F0F0"),
                       relief="flat",
                       borderwidth=0)
        
        style.map('.', 
                 background=[('active', colors.get("widget_bg", "white")),
                           ('selected', colors.get("selection_bg", "#0078d4"))],
                 foreground=[('active', colors.get("fg", "black")),
                           ('selected', colors.get("selection_fg", "white"))])
                 
        # Configure specific widget styles with modern appearance
        for style_name in ['TFrame', 'TLabel', 'TLabelFrame', 'TLabelFrame.Label', 'TCheckbutton']:
            style.configure(style_name, 
                           background=colors.get("bg", "#F0F0F0"), 
                           foreground=colors.get("fg", "black"),
                           relief="flat")
                           
        # Enhanced button styling
        style.configure('TButton', 
                       background=colors.get("widget_bg", "white"), 
                       foreground=colors.get("widget_fg", "black"), 
                       borderwidth=1,
                       relief="flat",
                       padding=(10, 5),
                       font=fonts.get("default", ("Segoe UI", 10)))
        
        style.map('TButton', 
                 background=[('active', colors.get("highlight", "#e1e1e1")),
                           ('pressed', colors.get("accent", "#0078d4"))],
                 foreground=[('active', colors.get("fg", "black")),
                           ('pressed', "white")],
                 relief=[('pressed', 'flat'), ('!pressed', 'flat')])
                 
        # Enhanced entry styling
        style.configure('TEntry', 
                       fieldbackground=colors.get("widget_bg", "white"), 
                       foreground=colors.get("widget_fg", "black"), 
                       insertcolor=colors.get("fg", "black"),
                       borderwidth=1,
                       relief="flat",
                       padding=5)
                       
        # Enhanced notebook styling
        style.configure('TNotebook', 
                       background=colors.get("bg", "#F0F0F0"),
                       borderwidth=0)
        
        style.configure('TNotebook.Tab', 
                       background=colors.get("widget_bg", "white"), 
                       foreground=colors.get("fg", "black"),
                       padding=(12, 8),
                       borderwidth=0)
        
        style.map('TNotebook.Tab', 
                 background=[('selected', colors.get("accent", "#0078d4")),
                           ('active', colors.get("highlight", "#e1e1e1"))],
                 foreground=[('selected', colors.get("selection_fg", "white")),
                           ('active', colors.get("fg", "black"))])
        
        # Enhanced progressbar styling
        style.configure('TProgressbar',
                       background=colors.get("accent", "#0078d4"),
                       troughcolor=colors.get("widget_bg", "white"),
                       borderwidth=0,
                       lightcolor=colors.get("accent", "#0078d4"),
                       darkcolor=colors.get("accent", "#0078d4"))
                 
        # Apply theme to canvas
        if hasattr(app, 'canvas') and app.canvas:
            app.canvas.config(bg=colors.get("canvas_bg", "white"))
            # Update all node colors with new theme
            app.canvas.update_node_colors()
            
            # Apply visual effects based on theme
            if effects.get("background_effects", True):
                app.canvas.setup_background_effects()
        
        # Apply fonts to text widgets
        default_font = fonts.get("default", ("Segoe UI", 10))
        monospace_font = fonts.get("monospace", ("Consolas", 10))
        
        for widget in [app.variables_text, app.log_text, app.global_vars_text]:
            if widget:
                widget.config(
                    bg=colors.get("widget_bg", "white"), 
                    fg=colors.get("widget_fg", "black"), 
                    insertbackground=colors.get("fg", "black"),
                    selectbackground=colors.get("selection_bg", "#0078d4"), 
                    selectforeground=colors.get("selection_fg", "white"),
                    font=monospace_font,
                    relief="flat",
                    borderwidth=1
                )
        
        # Apply special theme effects
        self._apply_special_effects(app, theme_name, effects)

    def _apply_special_effects(self, app, theme_name: str, effects: dict):
        """Apply special visual effects based on theme"""
        if not getattr(app, 'animation_enabled', False):
            return
            
        # Theme-specific effects
        if theme_name == 'quantum_glow':
            self._apply_quantum_effects(app)
        elif theme_name == 'glass_morphism':
            self._apply_glass_effects(app)
        elif theme_name == 'neon_synthwave':
            self._apply_synthwave_effects(app)

    def _apply_quantum_effects(self, app):
        """Apply quantum glow effects"""
        # Add quantum field background
        if hasattr(app, 'canvas') and app.canvas:
            app.canvas.create_quantum_field()

    def _apply_glass_effects(self, app):
        """Apply glassmorphism effects"""
        # Add glass-like transparency effects
        pass  # Would require more complex implementation

    def _apply_synthwave_effects(self, app):
        """Apply synthwave retro effects"""
        # Add scan lines and retro grid
        if hasattr(app, 'canvas') and app.canvas:
            app.canvas.create_scan_lines()