"""
Dialog windows for the Workflow Generator application.
Contains TemplateManager, LoadingScreen, SettingsPanel, and GeminiAPIPanel classes.
"""

import tkinter as tk
import tkinter.scrolledtext as scrolledtext
from tkinter import ttk, messagebox
import os
import json
import random
import math
from typing import Optional
from dataclasses import asdict
from PIL import Image, ImageTk

from gui.editors import TemplateEditor


class TemplateManager(tk.Toplevel):
    """GUI for managing user-created workflow templates."""
    def __init__(self, parent, app: 'WorkflowApp'):
        super().__init__(parent)
        self.app = app
        
        self.title("Template Manager")
        self.geometry("500x400")
        self.grab_set()
        self.transient(parent)

        # Get colors from either new theme system or legacy system
        if self.app.current_theme in self.app.theme_manager.get_theme_names():
            colors = self.app.theme_manager.get_colors(self.app.current_theme)
        else:
            colors = self.app.themes[self.app.current_theme]
        self.config(bg=colors["bg"])

        top_frame = ttk.Frame(self)
        top_frame.pack(fill=tk.X, padx=10, pady=10)
        ttk.Label(top_frame, text="Manage your custom templates.").pack(side=tk.LEFT)

        list_frame = ttk.Frame(self)
        list_frame.pack(expand=True, fill=tk.BOTH, padx=10)
        
        self.listbox = tk.Listbox(list_frame, bg=colors["widget_bg"], fg=colors["widget_fg"])
        self.listbox.pack(side=tk.LEFT, expand=True, fill=tk.BOTH)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.listbox.config(yscrollcommand=scrollbar.set)

        button_frame = ttk.Frame(self)
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(button_frame, text="Create", command=self.create_new).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Edit", command=self.edit_selected).pack(side=tk.LEFT)
        ttk.Button(button_frame, text="Delete", command=self.delete_selected).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Close", command=self.destroy).pack(side=tk.RIGHT)

        self.load_template_list()

    def load_template_list(self):
        self.listbox.delete(0, tk.END)
        try:
            for filename in sorted(os.listdir(self.app.templates_dir)):
                if filename.endswith(".json"):
                    self.listbox.insert(tk.END, filename)
        except Exception as e:
            self.app.show_error("Template Load Error", f"Failed to load template list: {e}")

    def create_new(self):
        editor = TemplateEditor(self, self.app)
        self.wait_window(editor)
        self.load_template_list()

    def edit_selected(self):
        selected = self.listbox.curselection()
        if not selected:
            self.app.show_warning("No Selection", "Please select a template to edit.")
            return
        template_name = self.listbox.get(selected[0])
        editor = TemplateEditor(self, self.app, template_name)
        self.wait_window(editor)
        self.load_template_list()

    def delete_selected(self):
        selected = self.listbox.curselection()
        if not selected:
            self.app.show_warning("No Selection", "Please select a template to delete.")
            return
        template_name = self.listbox.get(selected[0])
        
        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete '{template_name}'?", parent=self):
            try:
                os.remove(os.path.join(self.app.templates_dir, template_name))
                self.load_template_list()
                self.app.load_templates()
            except Exception as e:
                self.app.show_error("Delete Error", f"Failed to delete template: {e}")


class LoadingScreen:
    """A spectacular modern loading screen with mind-blowing visual effects."""
    def __init__(self, parent):
        self.root = tk.Toplevel(parent)
        self.root.title("WorkflowHunter")
        self.root.geometry("1000x700")
        self.root.configure(bg='#0a0a1a')  # Deep space black
        self.root.overrideredirect(True)  # Frameless window
        self.root.attributes('-alpha', 0.0)  # Start invisible

        # Center the window
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width - 1000) // 2
        y = (screen_height - 700) // 2
        self.root.geometry(f"1000x700+{x}+{y}")

        self.canvas = tk.Canvas(self.root, bg="#0a0a1a", highlightthickness=0)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # Animation variables
        self.animation_frame = 0
        self.particles = []
        self.neural_nodes = []
        self.connections = []
        self.rings = []
        
        # Create spectacular background
        self.create_animated_background()
        
        # Load and display the logo with enhanced effects
        self.setup_logo()
        
        # Create title with multiple text layers for depth
        self.create_title_with_effects()
        
        # Create neural network visualization
        self.create_neural_network()
        
        # Create floating particles
        self.create_particle_system()
        
        # Create progress indicator
        self.create_progress_system()
        
        # Start animations
        self.fade_in()
        self.animate_all()
        
        # Auto-close after spectacular show
        self.root.after(6000, self.fade_out)

    def create_animated_background(self):
        """Create a mesmerizing animated background"""
        # Create gradient effect with multiple overlapping rectangles
        for i in range(50):
            alpha = i / 50
            color_val = int(10 + alpha * 30)  # Gradient from dark to slightly lighter
            color = f"#{color_val:02x}{color_val:02x}{int(color_val*1.5):02x}"
            
            self.canvas.create_rectangle(
                0, i * 14, 1000, (i + 1) * 14,
                fill=color, outline="", stipple="gray25"
            )
        
        # Create dynamic grid pattern
        self.create_dynamic_grid()

    def create_dynamic_grid(self):
        """Create an animated grid that pulses"""
        grid_lines = []
        # Vertical lines
        for x in range(0, 1000, 40):
            line = self.canvas.create_line(
                x, 0, x, 700,
                fill="#1a1a3a", width=1, stipple="gray12"
            )
            grid_lines.append(line)
        
        # Horizontal lines
        for y in range(0, 700, 40):
            line = self.canvas.create_line(
                0, y, 1000, y,
                fill="#1a1a3a", width=1, stipple="gray12"
            )
            grid_lines.append(line)
        
        self.grid_lines = grid_lines

    def setup_logo(self):
        """Setup logo with glowing effects"""
        try:
            current_dir = os.path.dirname(os.path.abspath(__file__))
            assets_dir = os.path.join(current_dir, "..", "assets")
            image_path = os.path.join(assets_dir, "1.png")
            
            image = Image.open(image_path)
            # Larger, more impressive size
            resized_image = image.resize((300, 225), Image.Resampling.LANCZOS)
            self.photo = ImageTk.PhotoImage(resized_image)
            
            # Create multiple layers for glow effect
            for offset in range(5, 0, -1):
                glow = self.canvas.create_image(
                    500 + offset, 200 + offset, image=self.photo,
                    tags="logo_glow"
                )
                # Make glow layers slightly transparent
                self.canvas.itemconfig(glow, stipple="gray50")
            
            # Main logo on top
            self.logo_id = self.canvas.create_image(500, 200, image=self.photo, tags="logo")
            
        except Exception as e:
            print(f"Could not load image: {e}")
            # Create a stylized text logo instead
            self.logo_id = self.canvas.create_text(
                500, 200, text="⚡", font=("Arial", 120), fill="#00f0ff"
            )

    def create_title_with_effects(self):
        """Create title with spectacular text effects"""
        # Shadow/depth layers
        for i in range(3, 0, -1):
            shadow = self.canvas.create_text(
                500 + i*2, 320 + i*2, text="WORKFLOW HUNTER",
                font=("Orbitron", 36, "bold"), fill="#1a1a3a"
            )
        
        # Main title with gradient effect simulation
        self.title_id = self.canvas.create_text(
            500, 320, text="WORKFLOW HUNTER",
            font=("Orbitron", 36, "bold"), fill="#00f0ff"
        )
        
        # Subtitle with glow
        self.subtitle_id = self.canvas.create_text(
            500, 360, text="Advanced Neural Workflow Automation",
            font=("Inter", 14, "italic"), fill="#bd93f9"
        )
        
        # Version and creator info
        self.version_id = self.canvas.create_text(
            500, 390, text="v2.0 • Created by Vedant K",
            font=("Inter", 10), fill="#666699"
        )

    def create_neural_network(self):
        """Create an animated neural network visualization"""
        # Create nodes
        for i in range(12):
            angle = (i / 12) * 2 * 3.14159
            x = 500 + 150 * math.cos(angle)
            y = 350 + 100 * math.sin(angle)
            
            node = {
                'id': self.canvas.create_oval(x-6, y-6, x+6, y+6, 
                                            fill="#00d9ff", outline="#ffffff", width=2),
                'x': x, 'y': y,
                'pulse': random.random() * 6.28
            }
            self.neural_nodes.append(node)
        
        # Create connections between nodes
        for i in range(len(self.neural_nodes)):
            for j in range(i+1, len(self.neural_nodes)):
                if random.random() < 0.3:  # 30% connection probability
                    node1, node2 = self.neural_nodes[i], self.neural_nodes[j]
                    connection = self.canvas.create_line(
                        node1['x'], node1['y'], node2['x'], node2['y'],
                        fill="#333366", width=1, stipple="gray25"
                    )
                    self.connections.append(connection)

    def create_particle_system(self):
        """Create floating particles for ambient effect"""
        for _ in range(50):
            particle = {
                'id': self.canvas.create_oval(0, 0, 2, 2, fill="#66d9ff", outline=""),
                'x': random.randint(0, 1000),
                'y': random.randint(0, 700),
                'dx': random.uniform(-0.5, 0.5),
                'dy': random.uniform(-0.5, 0.5),
                'size': random.randint(1, 3),
                'life': random.randint(100, 300)
            }
            self.particles.append(particle)

    def create_progress_system(self):
        """Create an elegant progress indicator"""
        # Progress bar background
        self.progress_bg = self.canvas.create_rectangle(
            300, 500, 700, 520,
            fill="#1a1a3a", outline="#333366", width=2
        )
        
        # Progress bar fill
        self.progress_fill = self.canvas.create_rectangle(
            300, 500, 300, 520,
            fill="#00f0ff", outline=""
        )
        
        # Progress text
        self.progress_text = self.canvas.create_text(
            500, 540, text="Initializing Neural Networks...",
            font=("Inter", 11), fill="#d0d0ff"
        )
        
        # Loading dots
        self.loading_dots = self.canvas.create_text(
            500, 560, text="",
            font=("Inter", 14), fill="#00f0ff"
        )

    def animate_all(self):
        """Master animation controller"""
        if not hasattr(self.root, 'winfo_exists') or not self.root.winfo_exists():
            return
            
        self.animation_frame += 1
        
        # Animate neural network
        self.animate_neural_network()
        
        # Animate particles
        self.animate_particles()
        
        # Animate title glow
        self.animate_title_glow()
        
        # Animate progress
        self.animate_progress()
        
        # Animate grid pulse
        self.animate_grid_pulse()
        
        # Continue animation
        self.root.after(50, self.animate_all)

    def animate_neural_network(self):
        """Animate the neural network nodes"""
        import math
        for node in self.neural_nodes:
            node['pulse'] += 0.1
            intensity = (math.sin(node['pulse']) + 1) / 2
            
            # Pulsing size effect
            size = 4 + intensity * 4
            color_intensity = int(200 + intensity * 55)
            color = f"#{color_intensity:02x}{color_intensity:02x}ff"
            
            self.canvas.coords(node['id'], 
                             node['x']-size, node['y']-size,
                             node['x']+size, node['y']+size)
            self.canvas.itemconfig(node['id'], fill=color)

    def animate_particles(self):
        """Animate floating particles"""
        for particle in self.particles[:]:
            particle['x'] += particle['dx']
            particle['y'] += particle['dy']
            particle['life'] -= 1
            
            # Wrap around screen
            if particle['x'] < 0: particle['x'] = 1000
            if particle['x'] > 1000: particle['x'] = 0
            if particle['y'] < 0: particle['y'] = 700
            if particle['y'] > 700: particle['y'] = 0
            
            # Update position
            self.canvas.coords(particle['id'],
                             particle['x'], particle['y'],
                             particle['x']+particle['size'], particle['y']+particle['size'])
            
            # Remove dead particles
            if particle['life'] <= 0:
                self.canvas.delete(particle['id'])
                self.particles.remove(particle)
        
        # Add new particles
        if len(self.particles) < 40 and random.random() < 0.3:
            particle = {
                'id': self.canvas.create_oval(0, 0, 2, 2, fill="#66d9ff", outline=""),
                'x': random.randint(0, 1000),
                'y': random.randint(0, 700),
                'dx': random.uniform(-0.5, 0.5),
                'dy': random.uniform(-0.5, 0.5),
                'size': random.randint(1, 3),
                'life': random.randint(100, 300)
            }
            self.particles.append(particle)

    def animate_title_glow(self):
        """Animate title with cycling glow colors"""
        import math
        glow_intensity = (math.sin(self.animation_frame * 0.1) + 1) / 2
        
        # Cycle through neon colors
        colors = ["#00f0ff", "#ff00ff", "#00ff80", "#ff8000", "#8000ff"]
        color_index = (self.animation_frame // 20) % len(colors)
        
        # Adjust brightness based on pulse
        base_color = colors[color_index]
        self.canvas.itemconfig(self.title_id, fill=base_color)

    def animate_progress(self):
        """Animate progress bar and loading text"""
        # Update progress bar
        progress = min(100, (self.animation_frame * 2) % 120)
        progress_width = (progress / 100) * 400
        self.canvas.coords(self.progress_fill, 300, 500, 300 + progress_width, 520)
        
        # Update loading text
        texts = [
            "Initializing Neural Networks...",
            "Loading Quantum Algorithms...",
            "Calibrating Workflow Engine...",
            "Establishing Secure Connections...",
            "Optimizing Performance...",
            "Ready to Launch!"
        ]
        text_index = (self.animation_frame // 30) % len(texts)
        self.canvas.itemconfig(self.progress_text, text=texts[text_index])
        
        # Animate loading dots
        dots = "." * ((self.animation_frame // 10) % 4)
        self.canvas.itemconfig(self.loading_dots, text=dots)

    def animate_grid_pulse(self):
        """Animate grid with pulsing effect"""
        import math
        pulse = (math.sin(self.animation_frame * 0.05) + 1) / 2
        intensity = int(26 + pulse * 20)
        color = f"#{intensity:02x}{intensity:02x}{int(intensity*1.5):02x}"
        
        for line in self.grid_lines:
            self.canvas.itemconfig(line, fill=color)

    def fade_in(self):
        """Smooth fade-in effect"""
        alpha = self.root.attributes("-alpha")
        if alpha < 1.0:
            alpha += 0.03
            self.root.attributes("-alpha", alpha)
            self.root.after(30, self.fade_in)

    def fade_out(self):
        """Smooth fade-out effect"""
        alpha = self.root.attributes("-alpha")
        if alpha > 0.0:
            alpha -= 0.05
            self.root.attributes("-alpha", alpha)
            self.root.after(30, self.fade_out)
        else:
            self.root.destroy()


class SettingsPanel(tk.Toplevel):
    """GUI for managing application settings."""
    def __init__(self, parent, app: 'WorkflowApp'):
        super().__init__(parent)
        self.app = app
        
        self.title("Settings")
        self.geometry("400x300")
        self.grab_set()
        self.transient(parent)

        # Get colors from either new theme system or legacy system
        if self.app.current_theme in self.app.theme_manager.get_theme_names():
            colors = self.app.theme_manager.get_colors(self.app.current_theme)
        else:
            colors = self.app.themes[self.app.current_theme]
        self.config(bg=colors["bg"])

        # Create a main frame to hold the notebook with scrollbars
        main_frame = ttk.Frame(self)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Create a canvas and scrollbar for the notebook
        canvas = tk.Canvas(main_frame, bg=colors["bg"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(main_frame, orient=tk.VERTICAL, command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        # Configure scrolling
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Pack canvas and scrollbar
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Bind mousewheel to canvas for scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        scrollable_frame.bind("<MouseWheel>", _on_mousewheel)
        
        # Create notebook inside scrollable frame
        notebook = ttk.Notebook(scrollable_frame)
        notebook.pack(fill=tk.BOTH, expand=True)

        general_frame = ttk.Frame(notebook)
        notebook.add(general_frame, text="General")

        # Autosave settings
        autosave_frame = ttk.LabelFrame(general_frame, text="Autosave")
        autosave_frame.pack(fill=tk.X, padx=10, pady=10)

        self.autosave_var = tk.BooleanVar(value=self.app.autosave_enabled)
        autosave_check = ttk.Checkbutton(autosave_frame, text="Enable Autosave", variable=self.autosave_var)
        autosave_check.pack(anchor=tk.W, padx=5, pady=2)

        ttk.Label(autosave_frame, text="Autosave Interval (seconds):").pack(anchor=tk.W, padx=5, pady=2)
        self.autosave_interval_var = tk.IntVar(value=self.app.autosave_interval // 1000)
        ttk.Entry(autosave_frame, textvariable=self.autosave_interval_var, width=10).pack(anchor=tk.W, padx=5, pady=2)

        # Theme settings
        theme_frame = ttk.LabelFrame(general_frame, text="Theme")
        theme_frame.pack(fill=tk.X, padx=10, pady=10)

        self.theme_var = tk.StringVar(value=self.app.current_theme)
        # Add legacy themes
        for theme_name in self.app.themes:
            ttk.Radiobutton(theme_frame, text=theme_name.title(), value=theme_name, variable=self.theme_var).pack(anchor=tk.W, padx=5)
        # Add new themes
        for theme_name in self.app.theme_manager.get_theme_names():
            ttk.Radiobutton(theme_frame, text=theme_name, value=theme_name, variable=self.theme_var).pack(anchor=tk.W, padx=5)
        
        # Animation settings
        animation_frame = ttk.LabelFrame(general_frame, text="Animation")
        animation_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.animation_var = tk.BooleanVar(value=self.app.animation_enabled)
        animation_check = ttk.Checkbutton(animation_frame, text="Enable Neural Network Animation", variable=self.animation_var)
        animation_check.pack(anchor=tk.W, padx=5, pady=2)
        
        ttk.Label(animation_frame, text="Animation Speed:").pack(anchor=tk.W, padx=5, pady=(10, 2))
        self.animation_speed_var = tk.DoubleVar(value=getattr(self.app, 'animation_speed', 1.0))
        speed_scale = ttk.Scale(animation_frame, from_=0.1, to=3.0, variable=self.animation_speed_var, orient=tk.HORIZONTAL)
        speed_scale.pack(fill=tk.X, padx=5, pady=2)
        speed_label = ttk.Label(animation_frame, text="1.0x")
        speed_label.pack(anchor=tk.W, padx=5)
        
        # Update speed label when slider moves
        def update_speed_label(val):
            speed_label.config(text=f"{float(val):.1f}x")
        speed_scale.config(command=update_speed_label)
        
        # Adaptive Interface settings
        adaptive_frame = ttk.LabelFrame(general_frame, text="Adaptive Interface")
        adaptive_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.adaptive_var = tk.BooleanVar(value=self.app.adaptive_interface_enabled)
        adaptive_check = ttk.Checkbutton(adaptive_frame, text="Enable Adaptive Neural Interface", variable=self.adaptive_var)
        adaptive_check.pack(anchor=tk.W, padx=5, pady=2)

        # Gemini API settings
        gemini_frame = ttk.LabelFrame(general_frame, text="Gemini API")
        gemini_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(gemini_frame, text="API Key:").pack(anchor=tk.W, padx=5, pady=2)
        self.gemini_api_key_var = tk.StringVar(value=self.app.settings.get("gemini_api_key", ""))
        api_key_entry = ttk.Entry(gemini_frame, textvariable=self.gemini_api_key_var, width=40, show="*")
        api_key_entry.pack(anchor=tk.W, padx=5, pady=2)

        button_frame = ttk.Frame(self)
        button_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Button(button_frame, text="Save", command=self.save_settings).pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="Cancel", command=self.destroy).pack(side=tk.RIGHT)

    def save_settings(self):
        self.app.autosave_enabled = self.autosave_var.get()
        self.app.autosave_interval = self.autosave_interval_var.get() * 1000
        self.app.animation_enabled = self.animation_var.get()
        self.app.animation_speed = self.animation_speed_var.get()
        self.app.adaptive_interface_enabled = self.adaptive_var.get()
        self.app.set_theme(self.theme_var.get())
        
        # Save Gemini API key
        self.app.settings["gemini_api_key"] = self.gemini_api_key_var.get()
        self.app.save_settings()
        self.destroy()


class GeminiAPIPanel(tk.Toplevel):
    """GUI for interacting with the Gemini API to generate workflows."""
    
    def __init__(self, parent, app: 'WorkflowApp'):
        super().__init__(parent)
        self.app = app
        
        self.title("Gemini API Workflow Generator")
        self.geometry("700x500")
        self.grab_set()
        self.transient(parent)

        # Get colors from either new theme system or legacy system
        if self.app.current_theme in self.app.theme_manager.get_theme_names():
            colors = self.app.theme_manager.get_colors(self.app.current_theme)
        else:
            colors = self.app.themes[self.app.current_theme]
        self.config(bg=colors["bg"])

        # Create main frames
        top_frame = ttk.Frame(self)
        top_frame.pack(fill=tk.X, padx=10, pady=10)
        
        main_frame = ttk.Frame(self)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        
        button_frame = ttk.Frame(self)
        button_frame.pack(fill=tk.X, padx=10, pady=5)

        # Top frame - prompt entry
        ttk.Label(top_frame, text="Describe the workflow you want to create:").pack(anchor=tk.W)
        
        self.prompt_text = tk.Text(top_frame, height=4, wrap=tk.WORD)
        self.prompt_text.pack(fill=tk.X, pady=5)
        self.prompt_text.insert("1.0", "Create a workflow for subdomain enumeration using subfinder and amass")
        
        # Main frame - input and output areas
        paned_window = ttk.PanedWindow(main_frame, orient=tk.HORIZONTAL)
        paned_window.pack(fill=tk.BOTH, expand=True)
        
        # Left panel - JSON output
        left_frame = ttk.Frame(paned_window)
        paned_window.add(left_frame, weight=1)
        
        ttk.Label(left_frame, text="Generated Workflow JSON:").pack(anchor=tk.W)
        
        self.json_text = scrolledtext.ScrolledText(left_frame, wrap=tk.WORD)
        self.json_text.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Right panel - preview
        right_frame = ttk.Frame(paned_window)
        paned_window.add(right_frame, weight=1)
        
        ttk.Label(right_frame, text="Workflow Preview:").pack(anchor=tk.W)
        
        self.preview_text = scrolledtext.ScrolledText(right_frame, wrap=tk.WORD)
        self.preview_text.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Button frame
        ttk.Button(button_frame, text="Generate", command=self.generate_workflow).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Load into Editor", command=self.load_into_editor).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Save as Template", command=self.save_as_template).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Close", command=self.destroy).pack(side=tk.RIGHT)

    def generate_workflow(self):
        """Generate a workflow JSON using the Gemini API."""
        # Get the prompt
        prompt = self.prompt_text.get("1.0", tk.END).strip()
        if not prompt:
            self.app.show_warning("No Prompt", "Please enter a description for the workflow.")
            return
            
        # Get API key from settings
        api_key = self.app.settings.get("gemini_api_key", "")
        if not api_key:
            self.app.show_error("No API Key", "Please set your Gemini API key in Settings.")
            return
            
        # Show generating message
        self.json_text.delete("1.0", tk.END)
        self.json_text.insert("1.0", "Generating workflow... Please wait.")
        self.preview_text.delete("1.0", tk.END)
        self.preview_text.insert("1.0", "Generating workflow... Please wait.")
        self.update()
        
        try:
            # Import the gemini integration module
            from gemini_integration import generate_workflow_json
            
            # Generate the workflow
            workflow_data = generate_workflow_json(prompt, api_key)
            
            if workflow_data:
                # Display the JSON
                json_str = json.dumps(workflow_data, indent=2)
                self.json_text.delete("1.0", tk.END)
                self.json_text.insert("1.0", json_str)
                
                # Display a preview
                preview = f"Name: {workflow_data.get('name', 'N/A')}\n"
                preview += f"Description: {workflow_data.get('description', 'N/A')}\n"
                preview += f"Steps: {len(workflow_data.get('steps', []))}\n\n"
                
                for i, step in enumerate(workflow_data.get('steps', [])):
                    preview += f"Step {i+1}: {step.get('name', 'N/A')}\n"
                    preview += f"  Command: {step.get('command', 'N/A')}\n"
                    preview += f"  Description: {step.get('description', 'N/A')}\n\n"
                
                self.preview_text.delete("1.0", tk.END)
                self.preview_text.insert("1.0", preview)
            else:
                self.json_text.delete("1.0", tk.END)
                self.json_text.insert("1.0", "Failed to generate workflow. Please try again.")
                self.preview_text.delete("1.0", tk.END)
                self.preview_text.insert("1.0", "Failed to generate workflow. Please try again.")
                
        except Exception as e:
            self.app.show_error("Generation Error", f"Failed to generate workflow: {e}")
            self.json_text.delete("1.0", tk.END)
            self.json_text.insert("1.0", f"Error: {e}")
            self.preview_text.delete("1.0", tk.END)
            self.preview_text.insert("1.0", f"Error: {e}")

    def load_into_editor(self):
        """Load the generated workflow into the main editor."""
        try:
            json_str = self.json_text.get("1.0", tk.END).strip()
            if not json_str or json_str == "Generating workflow... Please wait.":
                self.app.show_warning("No Workflow", "Please generate a workflow first.")
                return
                
            workflow_data = json.loads(json_str)
            
            # Load the workflow into the main application
            from models import Workflow
            workflow = Workflow.from_dict(workflow_data)
            
            # Ask for confirmation
            if messagebox.askyesno("Load Workflow", "Load this workflow into the editor? Unsaved changes will be lost.", parent=self):
                self.app.current_workflow = workflow
                self.app.update_workflow_display()
                self.app.clear_log()
                self.destroy()
                
        except Exception as e:
            self.app.show_error("Load Error", f"Failed to load workflow: {e}")

    def save_as_template(self):
        """Save the generated workflow as a template."""
        try:
            json_str = self.json_text.get("1.0", tk.END).strip()
            if not json_str or json_str == "Generating workflow... Please wait.":
                self.app.show_warning("No Workflow", "Please generate a workflow first.")
                return
                
            workflow_data = json.loads(json_str)
            
            # Validate the workflow
            from models import Workflow
            workflow = Workflow.from_dict(workflow_data)
            
            # Convert to dict using to_dict() to ensure proper serialization
            workflow_dict = workflow.to_dict()
            
            # Save as a template
            filename = workflow.name.lower().replace(" ", "_").replace("/", "") + ".json"
            filepath = os.path.join(self.app.templates_dir, filename)
            
            with open(filepath, 'w') as f:
                json.dump(workflow_dict, f, indent=2)
                
            self.app.show_info("Success", f"Template saved as '{filename}'")
            self.app.load_templates()
            
        except Exception as e:
            self.app.show_error("Save Error", f"Failed to save template: {e}")