"""
Main application window for the Workflow Generator.
Contains the WorkflowApp class which orchestrates the entire GUI.
"""

import tkinter as tk
import tkinter.scrolledtext as scrolledtext
from tkinter import ttk, messagebox, filedialog
import json
import yaml
import uuid
import threading
import copy
import os
import sys
import logging
from datetime import datetime
from typing import Dict, List, Optional
from pathlib import Path

from models import Workflow, WorkflowStep, ExecutionResult, StepStatus, UserInteraction
from workflow_engine import WorkflowRunner, VariableResolver
from gui.canvas import WorkflowCanvas
from gui.editors import WorkflowEditor, TemplateEditor
from gui.dialogs import TemplateManager, LoadingScreen, SettingsPanel, GeminiAPIPanel
from gui.theme_manager import ThemeManager
from gui.file_manager import FileManager

logger = logging.getLogger(__name__)


class WorkflowApp:
    """Main application window"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.withdraw() # Hide the main window initially
        self.loading_screen = LoadingScreen(self.root)
        self.root.app = self
        self.root.title("Bug Bounty Workflow Generator")
        self.root.geometry("1200x800")
        
        self.current_workflow = Workflow()
        self.runner = WorkflowRunner()
        self.selected_step_id: Optional[str] = None
        self.current_filepath: Optional[str] = None
        self.autosave_enabled = True
        self.animation_enabled = True  # Neural network animation feature
        self.animation_speed = 1.0  # Default animation speed
        
        # Adaptive Neural Interface features
        self.user_interactions: List[UserInteraction] = []  # Track user interactions
        self.user_preferences = {}  # Store learned user preferences
        self.adaptive_interface_enabled = True  # Enable adaptive interface
        
        self.templates_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "templates")
        if not os.path.exists(self.templates_dir):
            os.makedirs(self.templates_dir)
            self.create_default_template()

        # Initialize theme manager
        self.theme_manager = ThemeManager(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "themes"))
        
        # Legacy themes for backward compatibility
        self.themes = {
            "light": {
                "bg": "#F0F0F0", "fg": "black", "widget_bg": "white", "widget_fg": "black",
                "canvas_bg": "white", "node_pending": "lightblue", "node_running": "yellow",
                "node_success": "lightgreen", "node_failed": "salmon", "node_skipped": "lightgrey",
                "node_timeout": "orange", "node_outline": "blue", "node_text": "black", "conn_color": "blue",
            },
            "dark": {
                "bg": "#2E2E2E", "fg": "#FFFFFF", "widget_bg": "#3C3C3C", "widget_fg": "#FFFFFF",
                "canvas_bg": "#2E2E2E", "node_pending": "#3A4A6A", "node_running": "#A8A838",
                "node_success": "#3D6B4D", "node_failed": "#7B4B4B", "node_skipped": "#555555",
                "node_timeout": "#A96013", "node_outline": "#6A8EC3", "node_text": "white", "conn_color": "#6A8EC3",
            }
        }
        self.current_theme = "light"
        self.style = ttk.Style(self.root)
        
        self.load_settings()

        self.autosave_interval = 60000  # 60 seconds in milliseconds
        self.last_saved_label = ttk.Label(self.root, text="", anchor=tk.W)
        self.last_saved_label.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=2)
        self.autosave_id = None

        self.create_ui()
        self.load_templates()
        self.set_theme("light")
        self.update_workflow_display()
        self.schedule_autosave()
    
    def show_error(self, title: str, message: str):
        """Standardized error reporting to the GUI"""
        logger.error(f"{title}: {message}")
        messagebox.showerror(title, message, parent=self.root)
        
    def show_warning(self, title: str, message: str):
        """Standardized warning reporting to the GUI"""
        logger.warning(f"{title}: {message}")
        messagebox.showwarning(title, message, parent=self.root)
        
    def show_info(self, title: str, message: str):
        """Standardized info reporting to the GUI"""
        logger.info(f"{title}: {message}")
        messagebox.showinfo(title, message, parent=self.root)

    def load_settings(self):
        try:
            with open("settings.json", 'r') as f:
                settings = json.load(f)
                self.current_theme = settings.get("theme", "light")
                self.autosave_enabled = settings.get("autosave_enabled", True)
                self.autosave_interval = settings.get("autosave_interval", 60000)
                self.animation_enabled = settings.get("animation_enabled", True)
                self.animation_speed = settings.get("animation_speed", 1.0)
                self.adaptive_interface_enabled = settings.get("adaptive_interface_enabled", True)
                self.user_preferences = settings.get("user_preferences", {})
                # Load Gemini API key
                self.settings = {
                    "gemini_api_key": settings.get("gemini_api_key", "")
                }
        except (FileNotFoundError, json.JSONDecodeError) as e:
            self.current_theme = "light"
            self.autosave_enabled = True
            self.autosave_interval = 60000
            self.settings = {
                "gemini_api_key": ""
            }
            self.show_warning("Settings Load Error", f"Could not load settings, using defaults: {e}")
        
        # Load user interaction data
        self._load_user_data()
    
    def _load_user_data(self):
        """Load user interaction data from disk"""
        try:
            if os.path.exists("user_data.json"):
                with open("user_data.json", 'r') as f:
                    user_data = json.load(f)
                    # Convert interaction data back to UserInteraction objects
                    interaction_data = user_data.get("interactions", [])
                    self.user_interactions = [UserInteraction(**data) for data in interaction_data]
                    self.user_preferences = user_data.get("preferences", {})
        except Exception as e:
            logger.error(f"Failed to load user data: {e}")

    def save_settings(self):
        settings = {
            "theme": self.current_theme,
            "autosave_enabled": self.autosave_enabled,
            "autosave_interval": self.autosave_interval,
            "animation_enabled": self.animation_enabled,
            "animation_speed": self.animation_speed,
            "adaptive_interface_enabled": self.adaptive_interface_enabled,
            "user_preferences": self.user_preferences,
            "gemini_api_key": self.settings.get("gemini_api_key", "")
        }
        try:
            with open("settings.json", 'w') as f:
                json.dump(settings, f, indent=2)
        except Exception as e:
            self.show_error("Settings Save Error", f"Failed to save settings: {e}")
    
    def track_user_interaction(self, action: str, target: str, context: str = "general", duration: float = 0.0):
        """Track a user interaction for adaptive interface learning"""
        if not self.adaptive_interface_enabled:
            return
            
        interaction = UserInteraction(
            timestamp=datetime.now().isoformat(),
            action=action,
            target=target,
            context=context,
            duration=duration
        )
        self.user_interactions.append(interaction)
        
        # Update user preferences based on interactions
        self._update_user_preferences(interaction)
        
        # Adapt interface based on context changes
        self._adapt_interface_to_context()
        
        # Save interactions periodically
        if len(self.user_interactions) % 10 == 0:
            self._save_user_data()
    
    def _adapt_interface_to_context(self):
        """Adapt the interface based on the current context"""
        if not self.adaptive_interface_enabled:
            return
            
        # Determine current context
        current_context = self._determine_current_context()
        
        # Re-apply theme to adapt colors
        self.set_theme(self.current_theme)
        
        # Rearrange UI elements based on usage patterns
        self._rearrange_ui_elements(current_context)
        
        # Create guidance particles for anticipatory guidance
        if self.canvas:
            self.canvas.create_guidance_particles(current_context)
        
        # Update recommendations panel
        self._update_recommendations_panel(current_context)
    
    def _update_recommendations_panel(self, context: str = "general"):
        """Update the recommendations panel with personalized suggestions"""
        if not self.adaptive_interface_enabled:
            return
            
        # Clear existing content
        for widget in self.recommendations_frame.winfo_children():
            widget.destroy()
        
        # Get recommendations
        recommendations = self.get_user_recommendations(context)
        
        # Create UI elements for recommendations
        if recommendations["steps"] or recommendations["templates"]:
            # Create a frame for steps
            if recommendations["steps"]:
                steps_label = ttk.Label(self.recommendations_frame, text="Suggested Steps:", font=("TkDefaultFont", 9, "bold"))
                steps_label.pack(anchor=tk.W, padx=5, pady=(5, 0))
                
                for step_name, count in recommendations["steps"][:3]:  # Top 3
                    step_btn = ttk.Button(
                        self.recommendations_frame, 
                        text=f"{step_name} ({count} uses)",
                        command=lambda name=step_name: self._add_recommended_step(name),
                        width=30
                    )
                    step_btn.pack(fill=tk.X, padx=5, pady=2)
            
            # Create a frame for templates
            if recommendations["templates"]:
                templates_label = ttk.Label(self.recommendations_frame, text="Suggested Templates:", font=("TkDefaultFont", 9, "bold"))
                templates_label.pack(anchor=tk.W, padx=5, pady=(10, 0))
                
                for template_name, count in recommendations["templates"][:2]:  # Top 2
                    # Strip .json extension for display
                    display_name = template_name.replace(".json", "") if template_name.endswith(".json") else template_name
                    template_btn = ttk.Button(
                        self.recommendations_frame, 
                        text=f"{display_name} ({count} uses)",
                        command=lambda name=template_name: self._load_recommended_template(name),
                        width=30
                    )
                    template_btn.pack(fill=tk.X, padx=5, pady=2)
        else:
            # Show a message when there are no recommendations yet
            no_rec_label = ttk.Label(
                self.recommendations_frame, 
                text="Use the application to get personalized recommendations",
                foreground="gray"
            )
            no_rec_label.pack(padx=5, pady=20)
    
    def _add_recommended_step(self, step_name: str):
        """Add a recommended step to the current workflow"""
        # Track this interaction
        self.track_user_interaction("ui_element_used", "recommended_step", "general")
        
        # Create a new step with the recommended name
        new_step = WorkflowStep(name=step_name)
        editor = WorkflowEditor(self.root, new_step, self.current_workflow)
        self.root.wait_window(editor)
        
        if new_step.name:
            self.current_workflow.steps.append(new_step)
            self.update_workflow_display()
            # Track this interaction
            self.track_user_interaction("step_added", new_step.name)
    
    def _load_recommended_template(self, template_name: str):
        """Load a recommended template"""
        # Track this interaction
        self.track_user_interaction("ui_element_used", "recommended_template", "general")
        
        # Find and load the template
        template = self.templates.get(template_name.replace(".json", "") if template_name.endswith(".json") else template_name)
        if template:
            self.load_template(template)
            # Track this interaction
            self.track_user_interaction("template_used", template.name)
        else:
            self.show_warning("Template Not Found", f"Could not find template: {template_name}")
    
    def _rearrange_ui_elements(self, context: str):
        """Rearrange UI elements based on usage patterns for the given context"""
        if not self.adaptive_interface_enabled or context not in self.user_preferences:
            return
            
        context_prefs = self.user_preferences[context]
        
        # Get frequently used templates and steps
        frequent_templates = context_prefs.get("frequently_used_templates", {})
        frequent_steps = context_prefs.get("frequently_used_steps", {})
        
        # Sort by frequency of use
        sorted_templates = sorted(frequent_templates.items(), key=lambda x: x[1], reverse=True)
        sorted_steps = sorted(frequent_steps.items(), key=lambda x: x[1], reverse=True)
        
        # For now, we'll just log this information
        # In a more advanced implementation, we could dynamically modify the UI
        if sorted_templates or sorted_steps:
            logger.info(f"Adaptive UI for {context}:")
            if sorted_templates:
                logger.info(f"  Top templates: {sorted_templates[:3]}")
            if sorted_steps:
                logger.info(f"  Top steps: {sorted_steps[:5]}")
    
    def _update_user_preferences(self, interaction: UserInteraction):
        """Update user preferences based on interactions"""
        # Initialize preference tracking if needed
        if interaction.context not in self.user_preferences:
            self.user_preferences[interaction.context] = {
                "frequently_used_steps": {},
                "frequently_used_templates": {},
                "preferred_tools": {},
                "ui_layout_preferences": {}
            }
        
        context_prefs = self.user_preferences[interaction.context]
        
        # Track frequently used steps
        if interaction.action == "step_added" or interaction.action == "step_executed":
            step_name = interaction.target
            context_prefs["frequently_used_steps"][step_name] = context_prefs["frequently_used_steps"].get(step_name, 0) + 1
        
        # Track frequently used templates
        if interaction.action == "template_used":
            template_name = interaction.target
            context_prefs["frequently_used_templates"][template_name] = context_prefs["frequently_used_templates"].get(template_name, 0) + 1
            
        # Track UI element usage
        if interaction.action == "ui_element_used":
            element_name = interaction.target
            context_prefs["ui_layout_preferences"][element_name] = context_prefs["ui_layout_preferences"].get(element_name, 0) + 1
            
        # Determine context from step names or commands
        self._infer_context_from_interaction(interaction)
        
        # Update predictive model
        self._update_predictive_model()
    
    def _update_predictive_model(self):
        """Simple predictive model based on frequency analysis"""
        # This is a basic implementation that could be enhanced with more sophisticated ML
        # For now, we'll just use frequency-based recommendations
        
        # Combine data from all contexts for overall preferences
        overall_steps = {}
        overall_templates = {}
        
        for context, prefs in self.user_preferences.items():
            for step, count in prefs.get("frequently_used_steps", {}).items():
                overall_steps[step] = overall_steps.get(step, 0) + count
                
            for template, count in prefs.get("frequently_used_templates", {}).items():
                overall_templates[template] = overall_templates.get(template, 0) + count
        
        # Store top recommendations
        self.user_preferences["recommendations"] = {
            "steps": sorted(overall_steps.items(), key=lambda x: x[1], reverse=True)[:10],
            "templates": sorted(overall_templates.items(), key=lambda x: x[1], reverse=True)[:5]
        }
    
    def _infer_context_from_interaction(self, interaction: UserInteraction):
        """Infer the context (recon, exploit, report) from interaction details"""
        target = interaction.target.lower()
        action = interaction.action.lower()
        
        # Determine context based on keywords
        if any(keyword in target for keyword in ["subfinder", "amass", "dns", "scan", "enum", "recon"]):
            interaction.context = "reconnaissance"
        elif any(keyword in target for keyword in ["exploit", "payload", "attack", "vuln", "nmap"]):
            interaction.context = "exploitation"
        elif any(keyword in target for keyword in ["report", "export", "document", "summary"]):
            interaction.context = "reporting"
    
    def get_user_recommendations(self, context: str = "general") -> Dict[str, List]:
        """Get recommendations for the user based on their interaction history"""
        if not self.adaptive_interface_enabled:
            return {"steps": [], "templates": []}
            
        # Get context-specific recommendations
        if context in self.user_preferences:
            context_prefs = self.user_preferences[context]
            steps = list(context_prefs.get("frequently_used_steps", {}).items())
            templates = list(context_prefs.get("frequently_used_templates", {}).items())
            
            # Sort by frequency
            steps.sort(key=lambda x: x[1], reverse=True)
            templates.sort(key=lambda x: x[1], reverse=True)
            
            return {
                "steps": steps[:5],  # Top 5 steps
                "templates": templates[:3]  # Top 3 templates
            }
        
        # Fallback to general recommendations
        return self.user_preferences.get("recommendations", {"steps": [], "templates": []})
    
    def _save_user_data(self):
        """Save user interaction data to disk"""
        try:
            user_data = {
                "interactions": [asdict(interaction) for interaction in self.user_interactions],
                "preferences": self.user_preferences
            }
            with open("user_data.json", 'w') as f:
                json.dump(user_data, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save user data: {e}")

    def create_default_template(self):
        recon_workflow = Workflow(
            name="Subdomain Reconnaissance",
            description="Comprehensive subdomain discovery and enumeration",
            tags=["reconnaissance", "subdomain", "discovery"]
        )
        steps = [
            WorkflowStep(name="Subfinder", command="subfinder -d {target} -o {output_dir}/subfinder.txt", pos_x=50, pos_y=50),
            WorkflowStep(name="Amass", command="amass enum -d {target} -o {output_dir}/amass.txt", pos_x=50, pos_y=150),
            WorkflowStep(name="Combine", command="cat {output_dir}/*.txt | sort -u > {output_dir}/all.txt", pos_x=300, pos_y=100),
            WorkflowStep(name="Httpx", command="httpx -l {output_dir}/all.txt -o {output_dir}/alive.txt", pos_x=550, pos_y=100)
        ]
        steps[2].dependencies = [steps[0].id, steps[1].id]
        steps[3].dependencies = [steps[2].id]
        recon_workflow.steps = steps
        
        filepath = os.path.join(self.templates_dir, "subdomain_recon.json")
        try:
            with open(filepath, 'w') as f:
                json.dump(recon_workflow.to_dict(), f, indent=2)
        except Exception as e:
            self.show_error("Template Creation Error", f"Failed to create default template: {e}")

    def create_ui(self):
        """Create the spectacular modern UI with enhanced visual appeal"""
        self.create_menu_bar()
        
        # Create main container with modern styling
        main_container = ttk.Frame(self.root)
        main_container.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        
        # Create top status bar with modern indicators
        self.create_modern_status_bar(main_container)
        
        # Create main content area with enhanced paned window
        main_paned = ttk.PanedWindow(main_container, orient=tk.HORIZONTAL)
        main_paned.pack(fill=tk.BOTH, expand=True, pady=(8, 0))
        
        # Left panel with modern workflow designer
        left_panel = self.create_left_panel(main_paned)
        main_paned.add(left_panel, weight=3)
        
        # Right panel with enhanced controls and visualizations
        right_panel = self.create_right_panel(main_paned)
        main_paned.add(right_panel, weight=2)
        
        # Create modern footer with enhanced information
        self.create_modern_footer()

    def create_modern_status_bar(self, parent):
        """Create a modern status bar with visual indicators"""
        status_frame = ttk.Frame(parent)
        status_frame.pack(fill=tk.X, pady=(0, 5))
        
        # Left side - workflow info
        left_status = ttk.Frame(status_frame)
        left_status.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        self.workflow_status_label = ttk.Label(
            left_status, text="● Ready", 
            foreground="green", font=("Segoe UI", 9, "bold")
        )
        self.workflow_status_label.pack(side=tk.LEFT, padx=(5, 10))
        
        # Center - theme indicator
        center_status = ttk.Frame(status_frame)
        center_status.pack(side=tk.LEFT)
        
        ttk.Label(center_status, text="Theme:", font=("Segoe UI", 9)).pack(side=tk.LEFT)
        self.theme_indicator = ttk.Label(
            center_status, text=self.current_theme.title(), 
            font=("Segoe UI", 9, "bold")
        )
        self.theme_indicator.pack(side=tk.LEFT, padx=(5, 15))
        
        # Right side - performance and animation indicators
        right_status = ttk.Frame(status_frame)
        right_status.pack(side=tk.RIGHT)
        
        # Animation status
        self.animation_indicator = ttk.Label(
            right_status, text="⚡ Animations", 
            foreground="blue" if self.animation_enabled else "gray",
            font=("Segoe UI", 9)
        )
        self.animation_indicator.pack(side=tk.RIGHT, padx=(10, 5))
        
        # Adaptive interface status
        self.adaptive_indicator = ttk.Label(
            right_status, text="🧠 Neural UI", 
            foreground="purple" if self.adaptive_interface_enabled else "gray",
            font=("Segoe UI", 9)
        )
        self.adaptive_indicator.pack(side=tk.RIGHT, padx=(10, 5))

    def create_left_panel(self, parent):
        """Create enhanced left panel with modern workflow designer"""
        left_frame = ttk.Frame(parent)
        
        # Workflow information section with modern styling
        info_section = ttk.LabelFrame(left_frame, text="🎯 Workflow Configuration", padding=10)
        info_section.pack(fill=tk.X, padx=5, pady=5)
        
        # Create grid layout for better organization
        info_grid = ttk.Frame(info_section)
        info_grid.pack(fill=tk.X)
        
        # Workflow name with modern styling
        ttk.Label(info_grid, text="Name:", font=("Segoe UI", 10, "bold")).grid(
            row=0, column=0, sticky=tk.W, padx=(0, 10), pady=5
        )
        self.workflow_name_var = tk.StringVar()
        self.workflow_name_var.trace('w', self.on_workflow_name_changed)
        name_entry = ttk.Entry(info_grid, textvariable=self.workflow_name_var, width=50, font=("Segoe UI", 10))
        name_entry.grid(row=0, column=1, sticky=tk.W+tk.E, pady=5)
        
        # Workflow description
        ttk.Label(info_grid, text="Description:", font=("Segoe UI", 10, "bold")).grid(
            row=1, column=0, sticky=tk.W, padx=(0, 10), pady=5
        )
        self.workflow_desc_var = tk.StringVar()
        self.workflow_desc_var.trace('w', self.on_workflow_desc_changed)
        desc_entry = ttk.Entry(info_grid, textvariable=self.workflow_desc_var, width=50, font=("Segoe UI", 10))
        desc_entry.grid(row=1, column=1, sticky=tk.W+tk.E, pady=5)
        
        info_grid.columnconfigure(1, weight=1)

        # Global variables section with enhanced styling
        global_vars_section = ttk.LabelFrame(left_frame, text="🌐 Global Variables", padding=10)
        global_vars_section.pack(fill=tk.X, padx=5, pady=5)

        self.global_vars_text = tk.Text(
            global_vars_section, height=4, relief=tk.FLAT, 
            font=("Consolas", 10), wrap=tk.WORD,
            bg="#f8f9fa", fg="#212529", insertbackground="#007acc"
        )
        self.global_vars_text.pack(fill=tk.X, padx=5, pady=2)
        self.global_vars_text.bind("<<Modified>>", self.on_global_vars_changed)
        
        # Workflow canvas section with modern toolbar
        canvas_section = ttk.LabelFrame(left_frame, text="🎨 Visual Workflow Designer", padding=5)
        canvas_section.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Modern toolbar with enhanced buttons
        toolbar = self.create_modern_toolbar(canvas_section)
        toolbar.pack(fill=tk.X, padx=5, pady=5)
        
        # Canvas container with enhanced frame
        canvas_container = ttk.Frame(canvas_section)
        canvas_container.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.canvas = WorkflowCanvas(canvas_container, self)
        
        # Enhanced scrollbars
        self.v_scroll = ttk.Scrollbar(canvas_container, orient=tk.VERTICAL, command=self.canvas.yview)
        self.h_scroll = ttk.Scrollbar(canvas_container, orient=tk.HORIZONTAL, command=self.canvas.xview)
        
        self.canvas.config(yscrollcommand=self.v_scroll.set, xscrollcommand=self.h_scroll.set)
        
        self.v_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.h_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Enhanced hint label with modern styling
        hint_frame = ttk.Frame(canvas_section)
        hint_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=(0, 5))
        
        ttk.Label(
            hint_frame, 
            text="💡 Hold Shift and drag between nodes to create connections • Right-click for context menu",
            font=("Segoe UI", 9), foreground="gray"
        ).pack(side=tk.LEFT)
        
        return left_frame

    def create_modern_toolbar(self, parent):
        """Create a modern toolbar with enhanced buttons"""
        toolbar = ttk.Frame(parent)
        
        # Left side - main actions
        left_tools = ttk.Frame(toolbar)
        left_tools.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # Enhanced action buttons with icons (using Unicode symbols)
        self.create_toolbar_button(left_tools, "➕ Add Step", self.add_step, "Add a new workflow step")
        self.create_toolbar_button(left_tools, "✏️ Edit Step", self.edit_step, "Edit selected step")
        self.create_toolbar_button(left_tools, "🗑️ Delete Step", self.delete_step, "Delete selected step")
        
        # Separator
        ttk.Separator(left_tools, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=10, pady=5)
        
        # Layout actions
        self.create_toolbar_button(left_tools, "📐 Auto Layout", lambda: self.canvas.auto_layout(), "Automatically arrange nodes")
        self.create_toolbar_button(left_tools, "🎯 Fit to Window", lambda: self.canvas.reset_zoom(), "Fit all nodes to window")
        
        # Right side - zoom controls
        right_tools = ttk.Frame(toolbar)
        right_tools.pack(side=tk.RIGHT)
        
        ttk.Label(right_tools, text="Zoom:", font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(0, 5))
        self.create_toolbar_button(right_tools, "🔍+", lambda: self.canvas.zoom_in(), "Zoom in", width=6)
        self.create_toolbar_button(right_tools, "🔍-", lambda: self.canvas.zoom_out(), "Zoom out", width=6)
        self.create_toolbar_button(right_tools, "🔄", lambda: self.canvas.reset_zoom(), "Reset zoom", width=6)
        
        return toolbar

    def create_toolbar_button(self, parent, text, command, tooltip=None, width=None):
        """Create a modern toolbar button with tooltip"""
        btn = ttk.Button(parent, text=text, command=command)
        if width:
            btn.config(width=width)
        btn.pack(side=tk.LEFT, padx=2)
        
        # Add tooltip if provided
        if tooltip:
            self.create_tooltip(btn, tooltip)
        
        return btn

    def create_tooltip(self, widget, text):
        """Create a tooltip for a widget"""
        def on_enter(event):
            tooltip = tk.Toplevel()
            tooltip.wm_overrideredirect(True)
            tooltip.wm_geometry(f"+{event.x_root+10}+{event.y_root+10}")
            label = ttk.Label(tooltip, text=text, background="#333333", foreground="white", font=("Segoe UI", 9))
            label.pack()
            widget.tooltip = tooltip
        
        def on_leave(event):
            if hasattr(widget, 'tooltip'):
                widget.tooltip.destroy()
                delattr(widget, 'tooltip')
        
        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)

    def create_right_panel(self, parent):
        """Create enhanced right panel with modern controls"""
        right_frame = ttk.Frame(parent)
        
        # Create enhanced notebook for tabbed interface
        self.right_notebook = ttk.Notebook(right_frame)
        self.right_notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Enhanced Execution tab
        execution_frame = self.create_execution_tab()
        self.right_notebook.add(execution_frame, text="⚡ Execution")
        
        # Enhanced AI Recommendations tab
        ai_frame = self.create_ai_recommendations_tab()
        self.right_notebook.add(ai_frame, text="🧠 AI Assistant")
        
        # Enhanced File Manager tab
        self.file_manager = FileManager(self.right_notebook, self)
        self.right_notebook.add(self.file_manager, text="📁 Files")
        
        # Enhanced Analytics tab
        analytics_frame = self.create_analytics_tab()
        self.right_notebook.add(analytics_frame, text="📊 Analytics")
        
        return right_frame

    def create_execution_tab(self):
        """Create enhanced execution tab"""
        execution_frame = ttk.Frame(self.right_notebook)
        
        # Variables section with modern styling
        vars_section = ttk.LabelFrame(execution_frame, text="🔧 Execution Variables", padding=10)
        vars_section.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Label(vars_section, text="Variables (key=value format):", font=("Segoe UI", 9, "bold")).pack(anchor=tk.W)
        self.variables_text = tk.Text(
            vars_section, height=6, relief=tk.FLAT, font=("Consolas", 10),
            bg="#f8f9fa", fg="#212529", insertbackground="#007acc"
        )
        self.variables_text.pack(fill=tk.X, padx=5, pady=2)
        self.variables_text.insert("1.0", "target=example.com\noutput_dir=/tmp/output")
        
        # Execution controls with modern buttons
        exec_section = ttk.LabelFrame(execution_frame, text="🎮 Execution Controls", padding=10)
        exec_section.pack(fill=tk.X, padx=5, pady=5)
        
        exec_buttons = ttk.Frame(exec_section)
        exec_buttons.pack(fill=tk.X, pady=5)
        
        # Enhanced execution buttons
        self.create_exec_button(exec_buttons, "🔍 Dry Run", self.dry_run_workflow, "Test workflow without execution")
        self.create_exec_button(exec_buttons, "▶️ Execute", self.execute_workflow, "Execute workflow")
        self.create_exec_button(exec_buttons, "⏹️ Abort", self.abort_execution, "Stop execution")
        
        # Separator frame for spacing
        ttk.Frame(exec_buttons, width=20).pack(side=tk.LEFT)
        
        self.create_exec_button(exec_buttons, "🔄 Restart", self.restart_application, "Restart application")
        
        # Execution log with enhanced styling
        log_section = ttk.LabelFrame(execution_frame, text="📋 Execution Log", padding=5)
        log_section.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.log_text = scrolledtext.ScrolledText(
            log_section, state=tk.DISABLED, relief=tk.FLAT,
            font=("Consolas", 9), bg="#1e1e1e", fg="#d4d4d4",
            insertbackground="#ffffff", wrap=tk.WORD
        )
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        return execution_frame

    def create_exec_button(self, parent, text, command, tooltip):
        """Create an execution button with enhanced styling"""
        btn = ttk.Button(parent, text=text, command=command)
        btn.pack(side=tk.LEFT, padx=2)
        self.create_tooltip(btn, tooltip)
        return btn

    def create_ai_recommendations_tab(self):
        """Create AI recommendations tab with enhanced interface"""
        ai_frame = ttk.Frame(self.right_notebook)
        
        # Recommendations panel (enhanced adaptive interface)
        self.recommendations_frame = ttk.LabelFrame(ai_frame, text="🎯 Smart Recommendations", padding=10)
        self.recommendations_frame.pack(fill=tk.X, padx=5, pady=5)
        self._update_recommendations_panel()
        
        # AI insights section
        insights_section = ttk.LabelFrame(ai_frame, text="💡 AI Insights", padding=10)
        insights_section.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.insights_text = scrolledtext.ScrolledText(
            insights_section, height=8, relief=tk.FLAT, font=("Segoe UI", 10),
            bg="#f8f9fa", fg="#212529", wrap=tk.WORD, state=tk.DISABLED
        )
        self.insights_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Add some sample insights
        self.insights_text.config(state=tk.NORMAL)
        self.insights_text.insert(tk.END, "🔍 AI Analysis:\n\n")
        self.insights_text.insert(tk.END, "• Your workflow shows efficient dependency management\n")
        self.insights_text.insert(tk.END, "• Consider adding error handling for network operations\n")
        self.insights_text.insert(tk.END, "• Recommended: Parallel execution for independent steps\n")
        self.insights_text.config(state=tk.DISABLED)
        
        return ai_frame

    def create_analytics_tab(self):
        """Create analytics tab with workflow metrics"""
        analytics_frame = ttk.Frame(self.right_notebook)
        
        # Workflow metrics
        metrics_section = ttk.LabelFrame(analytics_frame, text="📈 Workflow Metrics", padding=10)
        metrics_section.pack(fill=tk.X, padx=5, pady=5)
        
        # Create metrics display
        metrics_grid = ttk.Frame(metrics_section)
        metrics_grid.pack(fill=tk.X)
        
        # Steps count
        ttk.Label(metrics_grid, text="Steps:", font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky=tk.W)
        self.steps_count_label = ttk.Label(metrics_grid, text="0", font=("Segoe UI", 9))
        self.steps_count_label.grid(row=0, column=1, sticky=tk.W, padx=(5, 20))
        
        # Dependencies count
        ttk.Label(metrics_grid, text="Dependencies:", font=("Segoe UI", 9, "bold")).grid(row=0, column=2, sticky=tk.W)
        self.deps_count_label = ttk.Label(metrics_grid, text="0", font=("Segoe UI", 9))
        self.deps_count_label.grid(row=0, column=3, sticky=tk.W, padx=(5, 0))
        
        # Complexity indicator
        ttk.Label(metrics_grid, text="Complexity:", font=("Segoe UI", 9, "bold")).grid(row=1, column=0, sticky=tk.W, pady=(5, 0))
        self.complexity_label = ttk.Label(metrics_grid, text="Simple", font=("Segoe UI", 9), foreground="green")
        self.complexity_label.grid(row=1, column=1, sticky=tk.W, padx=(5, 20), pady=(5, 0))
        
        # Usage statistics
        stats_section = ttk.LabelFrame(analytics_frame, text="📊 Usage Statistics", padding=10)
        stats_section.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.stats_text = scrolledtext.ScrolledText(
            stats_section, height=6, relief=tk.FLAT, font=("Segoe UI", 9),
            bg="#f8f9fa", fg="#212529", wrap=tk.WORD, state=tk.DISABLED
        )
        self.stats_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        return analytics_frame

    def create_modern_footer(self):
        """Create modern footer with enhanced status information"""
        footer_frame = ttk.Frame(self.root)
        footer_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=5, pady=2)
        
        # Left side - autosave status
        self.last_saved_label = ttk.Label(
            footer_frame, text="", anchor=tk.W, font=("Segoe UI", 8)
        )
        self.last_saved_label.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # Right side - application status
        status_right = ttk.Frame(footer_frame)
        status_right.pack(side=tk.RIGHT)
        
        ttk.Label(status_right, text="Ready", font=("Segoe UI", 8), foreground="green").pack(side=tk.RIGHT, padx=(5, 0))

    def schedule_autosave(self):
        if self.autosave_id:
            self.root.after_cancel(self.autosave_id)
        if self.autosave_enabled:
            self.autosave_id = self.root.after(self.autosave_interval, self.autosave_workflow)

    def autosave_workflow(self):
        if self.current_filepath:
            try:
                data = self.current_workflow.to_dict()
                with open(self.current_filepath, 'w') as f:
                    if self.current_filepath.endswith(('.yaml', '.yml')):
                        yaml.dump(data, f, default_flow_style=False)
                    else:
                        json.dump(data, f, indent=2)
                self.last_saved_label.config(text=f"Last saved: {datetime.now().strftime('%H:%M:%S')}")
            except Exception as e:
                logger.error(f"Autosave failed: {e}")
                # We don't show an error dialog for autosave failures to avoid interrupting the user
        self.schedule_autosave() # Reschedule the next autosave
    
    def on_step_animation_update(self, step_id: str, event: str, status: Optional[StepStatus] = None):
        """Callback to handle animation updates during workflow execution"""
        if not self.animation_enabled:
            return
            
        # Start animation when step begins
        if event == "start":
            # Find all connections leading to this step
            step = next((s for s in self.current_workflow.steps if s.id == step_id), None)
            if step and self.canvas:
                # Track this interaction
                self.track_user_interaction("step_executed", step.name)
                
                # Create particles for each dependency connection
                for dep_id in step.dependencies:
                    # Find the connection line
                    for conn_id in self.canvas.connections:
                        tags = self.canvas.gettags(conn_id)
                        if f"conn-from-{dep_id}" in tags and f"conn-to-{step_id}" in tags:
                            # Determine activity type based on step command
                            dep_step = next((s for s in self.current_workflow.steps if s.id == dep_id), None)
                            activity_type = "generic"
                            if dep_step:
                                command = dep_step.command.lower()
                                if "dns" in command or "dig" in command or "nslookup" in command:
                                    activity_type = "dns"
                                elif "http" in command or "curl" in command or "wget" in command:
                                    activity_type = "http"
                                elif "scp" in command or "rsync" in command or "ftp" in command:
                                    activity_type = "file"
                            
                            # Create a particle for this connection
                            self.canvas.create_particle(conn_id, activity_type)
                            break
        
        # Handle completion if needed
        elif event == "complete" and status:
            # Could add completion effects here
            pass

    def create_menu_bar(self):
        """Create the enhanced application menu bar with modern styling"""
        menubar = tk.Menu(self.root, font=("Segoe UI", 9))
        self.root.config(menu=menubar)
        
        # File menu with enhanced options
        file_menu = tk.Menu(menubar, tearoff=0, font=("Segoe UI", 9))
        menubar.add_cascade(label="📁 File", menu=file_menu)
        file_menu.add_command(label="🆕 New Workflow", command=self.new_workflow, accelerator="Ctrl+N")
        file_menu.add_command(label="📂 Open Workflow", command=self.open_workflow, accelerator="Ctrl+O")
        file_menu.add_command(label="💾 Save Workflow", command=self.save_workflow, accelerator="Ctrl+S")
        file_menu.add_command(label="💾 Save As...", command=self.save_workflow_as, accelerator="Ctrl+Shift+S")
        file_menu.add_separator()
        file_menu.add_command(label="📤 Export Execution Log...", command=self.export_execution_log)
        file_menu.add_separator()
        file_menu.add_command(label="❌ Exit", command=self.root.quit, accelerator="Alt+F4")
        
        # Templates menu with enhanced organization
        self.templates_menu = tk.Menu(menubar, tearoff=0, font=("Segoe UI", 9))
        menubar.add_cascade(label="📋 Templates", menu=self.templates_menu)
        
        # AI menu with advanced features
        ai_menu = tk.Menu(menubar, tearoff=0, font=("Segoe UI", 9))
        menubar.add_cascade(label="🤖 AI Assistant", menu=ai_menu)
        ai_menu.add_command(label="✨ Generate with Gemini...", command=self.open_gemini_panel)
        ai_menu.add_separator()
        ai_menu.add_command(label="🧠 Neural Recommendations", command=self.toggle_adaptive_interface)
        ai_menu.add_command(label="📊 Workflow Analysis", command=lambda: self.right_notebook.select(3))
        
        # View menu for display options
        view_menu = tk.Menu(menubar, tearoff=0, font=("Segoe UI", 9))
        menubar.add_cascade(label="👁️ View", menu=view_menu)
        view_menu.add_command(label="🎨 Canvas Grid", command=self.toggle_canvas_grid)
        view_menu.add_command(label="⚡ Animations", command=self.toggle_animation)
        view_menu.add_separator()
        view_menu.add_command(label="🔍 Zoom In", command=lambda: self.canvas.zoom_in(), accelerator="Ctrl++")
        view_menu.add_command(label="🔍 Zoom Out", command=lambda: self.canvas.zoom_out(), accelerator="Ctrl+-")
        view_menu.add_command(label="🎯 Reset Zoom", command=lambda: self.canvas.reset_zoom(), accelerator="Ctrl+0")
        view_menu.add_separator()
        view_menu.add_command(label="📐 Auto Layout", command=lambda: self.canvas.auto_layout())
        
        # Enhanced theme menu with categorized themes
        theme_menu = tk.Menu(menubar, tearoff=0, font=("Segoe UI", 9))
        menubar.add_cascade(label="🎨 Themes", menu=theme_menu)
        
        # Professional themes
        professional_menu = tk.Menu(theme_menu, tearoff=0, font=("Segoe UI", 9))
        theme_menu.add_cascade(label="💼 Professional", menu=professional_menu)
        professional_menu.add_command(label="☀️ Light Mode", command=lambda: self.set_theme("light"))
        professional_menu.add_command(label="🌙 Dark Mode", command=lambda: self.set_theme("dark"))
        professional_menu.add_command(label="❄️ Nordic Breeze", command=lambda: self.set_theme("Nordic Breeze"))
        professional_menu.add_command(label="💎 Premium Dark", command=lambda: self.set_theme("Premium Dark"))
        
        # Futuristic themes
        futuristic_menu = tk.Menu(theme_menu, tearoff=0, font=("Segoe UI", 9))
        theme_menu.add_cascade(label="🚀 Futuristic", menu=futuristic_menu)
        futuristic_menu.add_command(label="⚡ Quantum Glow", command=lambda: self.set_theme("Quantum Glow"))
        futuristic_menu.add_command(label="🔮 Cyber Noir", command=lambda: self.set_theme("Cyber Noir"))
        futuristic_menu.add_command(label="🌊 Neon Synthwave", command=lambda: self.set_theme("Neon Synthwave"))
        futuristic_menu.add_command(label="💠 Holographic UI", command=lambda: self.set_theme("Holographic UI"))
        
        # Special themes
        special_menu = tk.Menu(theme_menu, tearoff=0, font=("Segoe UI", 9))
        theme_menu.add_cascade(label="✨ Special", menu=special_menu)
        special_menu.add_command(label="💎 Glass Morphism", command=lambda: self.set_theme("Glass Morphism"))
        special_menu.add_command(label="🎯 Matrix Code", command=lambda: self.set_theme("Matrix Code"))
        
        theme_menu.add_separator()
        theme_menu.add_command(label="🎨 Customize Theme...", command=self.open_theme_customizer)

        # Tools menu
        tools_menu = tk.Menu(menubar, tearoff=0, font=("Segoe UI", 9))
        menubar.add_cascade(label="🔧 Tools", menu=tools_menu)
        tools_menu.add_command(label="⚙️ Preferences...", command=self.open_settings_panel)
        tools_menu.add_command(label="🎮 Performance Monitor", command=self.open_performance_monitor)
        tools_menu.add_separator()
        tools_menu.add_command(label="🔄 Restart Application", command=self.restart_application)
        tools_menu.add_command(label="📋 System Info", command=self.show_system_info)

        # Help menu with comprehensive assistance
        help_menu = tk.Menu(menubar, tearoff=0, font=("Segoe UI", 9))
        menubar.add_cascade(label="❓ Help", menu=help_menu)
        help_menu.add_command(label="📖 Workflow JSON Guide", command=self.show_workflow_json_help)
        help_menu.add_command(label="⌨️ Keyboard Shortcuts", command=self.show_keyboard_shortcuts)
        help_menu.add_separator()
        help_menu.add_command(label="🆕 What's New", command=self.show_whats_new)
        help_menu.add_command(label="ℹ️ About WorkflowHunter", command=self.show_about_dialog)
        
        # Bind keyboard shortcuts
        self.root.bind_all('<Control-n>', lambda e: self.new_workflow())
        self.root.bind_all('<Control-o>', lambda e: self.open_workflow())
        self.root.bind_all('<Control-s>', lambda e: self.save_workflow())
        self.root.bind_all('<Control-Shift-S>', lambda e: self.save_workflow_as())
        self.root.bind_all('<Control-plus>', lambda e: self.canvas.zoom_in())
        self.root.bind_all('<Control-minus>', lambda e: self.canvas.zoom_out())
        self.root.bind_all('<Control-0>', lambda e: self.canvas.reset_zoom())

    def toggle_canvas_grid(self):
        """Toggle canvas grid visibility"""
        if hasattr(self.canvas, 'background_grid_enabled'):
            self.canvas.background_grid_enabled = not self.canvas.background_grid_enabled
            if self.canvas.background_grid_enabled:
                self.canvas.create_background_grid()
            else:
                self.canvas.delete("bg_grid")

    def open_theme_customizer(self):
        """Open theme customization dialog"""
        messagebox.showinfo("Theme Customizer", "Theme customization feature coming soon!\n\nFor now, you can manually edit theme JSON files in the themes/ directory.")

    def open_performance_monitor(self):
        """Open performance monitoring dialog"""
        try:
            import psutil
        except ImportError:
            messagebox.showwarning("Missing Dependency", "Performance monitoring requires 'psutil' package.\nInstall with: pip install psutil")
            return
            
        import platform
        
        perf_window = tk.Toplevel(self.root)
        perf_window.title("Performance Monitor")
        perf_window.geometry("400x300")
        perf_window.transient(self.root)
        
        perf_text = scrolledtext.ScrolledText(perf_window, wrap=tk.WORD, font=("Consolas", 9))
        perf_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        try:
            # Get system information
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            
            info = f"""🖥️ System Performance Monitor

💻 CPU Usage: {cpu_percent}%
🧠 Memory Usage: {memory.percent}%
💾 Available Memory: {memory.available / (1024**3):.1f} GB
📊 Total Memory: {memory.total / (1024**3):.1f} GB

🔧 System Information:
Platform: {platform.system()} {platform.release()}
Architecture: {platform.architecture()[0]}
Processor: {platform.processor()}

⚡ Application Performance:
Animation Enabled: {'Yes' if self.animation_enabled else 'No'}
Neural UI Enabled: {'Yes' if self.adaptive_interface_enabled else 'No'}
Active Particles: {len(getattr(self.canvas, 'particles', {}))}
Workflow Steps: {len(self.current_workflow.steps)}
"""
        except Exception as e:
            info = f"Performance monitoring unavailable: {e}"
        
        perf_text.insert("1.0", info)
        perf_text.config(state=tk.DISABLED)

    def show_system_info(self):
        """Show system information dialog"""
        info = f"""WorkflowHunter v2.0
Advanced Neural Workflow Automation

Created by: Vedant K
Theme System: Enhanced Multi-Theme Engine
AI Features: Neural Recommendations, Adaptive UI
Visual Effects: Quantum Particles, Dynamic Animations

Current Theme: {self.current_theme}
Animation Status: {'Enabled' if self.animation_enabled else 'Disabled'}
Neural UI: {'Active' if self.adaptive_interface_enabled else 'Inactive'}
"""
        messagebox.showinfo("System Information", info)

    def show_keyboard_shortcuts(self):
        """Show keyboard shortcuts dialog"""
        shortcuts = """⌨️ Keyboard Shortcuts

📁 File Operations:
Ctrl+N - New Workflow
Ctrl+O - Open Workflow  
Ctrl+S - Save Workflow
Ctrl+Shift+S - Save As

🎨 Canvas Controls:
Ctrl++ - Zoom In
Ctrl+- - Zoom Out
Ctrl+0 - Reset Zoom
Shift+Drag - Create Connection

🎮 Navigation:
Right Click - Context Menu
Double Click - Edit Step
Ctrl+Click - Multi-select

⚡ Special Features:
F5 - Refresh/Restart
F11 - Toggle Fullscreen
"""
        messagebox.showinfo("Keyboard Shortcuts", shortcuts)

    def show_whats_new(self):
        """Show what's new dialog"""
        whats_new = """🆕 What's New in WorkflowHunter v2.0

✨ Spectacular Visual Overhaul:
• 8 stunning new themes including Quantum Glow, Matrix Code
• Enhanced particle animations with trailing effects
• Neural network visualization in loading screen
• Glassmorphism and holographic UI effects

🧠 AI-Powered Features:
• Neural recommendations based on usage patterns
• Adaptive interface that learns your preferences
• Smart workflow analysis and optimization
• Context-aware step suggestions

🎨 Modern UI Enhancements:
• Professional status bars and indicators
• Enhanced canvas with background effects
• Modern toolbar with tooltips
• Comprehensive analytics dashboard

⚡ Performance Improvements:
• Optimized animation engine
• Better memory management
• Faster theme switching
• Smooth visual transitions
"""
        messagebox.showinfo("What's New", whats_new)

    def show_about_dialog(self):
        """Show enhanced about dialog"""
        about_text = """
🚀 WorkflowHunter v2.0
Advanced Neural Workflow Automation

A cutting-edge workflow automation tool with AI-powered
features and spectacular visual effects.

Created by: Vedant K
Built with: Python, Tkinter, Neural Networks
Features: 8+ Themes, AI Assistant, Visual Effects

© 2024 - Designed for Professional Excellence
"""
        messagebox.showinfo("About WorkflowHunter", about_text)

    def load_templates(self):
        """Load templates from the templates directory and update the menu."""
        self.templates = {}
        self.templates_menu.delete(0, tk.END)
        
        try:
            for filename in sorted(os.listdir(self.templates_dir)):
                if filename.endswith(".json"):
                    filepath = os.path.join(self.templates_dir, filename)
                    with open(filepath, 'r') as f:
                        data = json.load(f)
                        workflow = Workflow.from_dict(data)
                        self.templates[workflow.name] = workflow
        except Exception as e:
            self.show_error("Template Load Error", f"Failed to load templates: {e}")

        for name, template in self.templates.items():
            self.templates_menu.add_command(
                label=name,
                command=lambda t=template: self.load_template(t)
            )
        
        if self.templates:
            self.templates_menu.add_separator()
            
        self.templates_menu.add_command(label="Manage Templates...", command=self.open_template_manager)

    def open_template_manager(self):
        TemplateManager(self.root, self)

    def export_execution_log(self):
        """Export the execution log to a text file."""
        filename = filedialog.asksaveasfilename(
            title="Export Execution Log As",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            parent=self.root
        )
        if filename:
            try:
                log_content = self.log_text.get("1.0", tk.END)
                with open(filename, 'w') as f:
                    f.write(log_content)
                self.show_info("Success", "Execution log exported successfully")
            except Exception as e:
                self.show_error("Export Error", f"Failed to export log: {e}")

    def open_settings_panel(self):
        SettingsPanel(self.root, self)

    def open_gemini_panel(self):
        """Open the Gemini API panel for generating workflows."""
        GeminiAPIPanel(self.root, self)

    def set_theme(self, theme_name: str):
        # Check if it's a new theme
        if theme_name in self.theme_manager.get_theme_names():
            # Apply new theme using theme manager
            self.current_theme = theme_name
            self.theme_manager.apply_theme(self, theme_name)
            return
        elif theme_name not in self.themes:
            return
            
        # Apply legacy theme
        self.current_theme = theme_name
        colors = self.themes[theme_name].copy()  # Create a copy to modify
        
        # Adapt colors based on current context
        current_context = self._determine_current_context()
        if current_context == "reconnaissance":
            # Blue-themed colors for reconnaissance
            colors["node_pending"] = "#3A4A6A"
            colors["node_running"] = "#4A90E2"
            colors["node_success"] = "#3D6B4D"
            colors["conn_color"] = "#4A90E2"
        elif current_context == "exploitation":
            # Red-themed colors for exploitation
            colors["node_pending"] = "#7B4B4B"
            colors["node_running"] = "#D0021B"
            colors["node_success"] = "#3D6B4D"
            colors["conn_color"] = "#D0021B"
        elif current_context == "reporting":
            # Green-themed colors for reporting
            colors["node_pending"] = "#3D6B4D"
            colors["node_running"] = "#7ED321"
            colors["node_success"] = "#3D6B4D"
            colors["conn_color"] = "#7ED321"
        
        self.root.config(bg=colors["bg"])
        self.style.theme_use('default')
        self.style.configure('.', background=colors["bg"], foreground=colors["fg"], fieldbackground=colors["widget_bg"], troughcolor=colors["bg"])
        self.style.map('.', background=[('active', colors["widget_bg"])] , foreground=[('active', colors["fg"])] )
        for style_name in ['TFrame', 'TLabel', 'TLabelFrame', 'TLabelFrame.Label', 'TCheckbutton']:
            self.style.configure(style_name, background=colors["bg"], foreground=colors["fg"])
        self.style.configure('TButton', background=colors["widget_bg"], foreground=colors["fg"], borderwidth=1)
        self.style.map('TButton', background=[('active', colors["bg"])] , foreground=[('active', colors["fg"])] )
        self.style.configure('TEntry', fieldbackground=colors["widget_bg"], foreground=colors["widget_fg"], insertcolor=colors["fg"])
        self.style.configure('TNotebook', background=colors["bg"])
        self.style.configure('TNotebook.Tab', background=colors["widget_bg"], foreground=colors["fg"])
        self.style.map('TNotebook.Tab', background=[('selected', colors["bg"])] , foreground=[('selected', colors["fg"])] )
        for widget in [self.variables_text, self.log_text, self.global_vars_text]:
            if widget:
                widget.config(bg=colors["widget_bg"], fg=colors["widget_fg"], insertbackground=colors["fg"],
                              selectbackground=colors["fg"], selectforeground=colors["bg"])
        if self.canvas:
            self.canvas.config(bg=colors["canvas_bg"])
            # Update all node colors with new theme
            self.canvas.update_node_colors()
    
    def _determine_current_context(self) -> str:
        """Determine the current context based on workflow content and user preferences"""
        # First, check the current workflow for context clues
        if self.current_workflow:
            # Look for keywords in workflow name and step names
            workflow_text = (self.current_workflow.name + " " + 
                           " ".join([step.name for step in self.current_workflow.steps])).lower()
            
            if any(keyword in workflow_text for keyword in ["subfinder", "amass", "dns", "scan", "enum", "recon"]):
                return "reconnaissance"
            elif any(keyword in workflow_text for keyword in ["exploit", "payload", "attack", "vuln", "nmap"]):
                return "exploitation"
            elif any(keyword in workflow_text for keyword in ["report", "export", "document", "summary"]):
                return "reporting"
        
        # If no clear context from workflow, use recent user interactions
        recent_interactions = self.user_interactions[-10:]  # Last 10 interactions
        context_counts = {"reconnaissance": 0, "exploitation": 0, "reporting": 0}
        
        for interaction in recent_interactions:
            if interaction.context in context_counts:
                context_counts[interaction.context] += 1
        
        # Return the most frequent context
        if max(context_counts.values()) > 0:
            return max(context_counts, key=context_counts.get)
        
        # Default to general context
        return "general"

    def show_workflow_json_help(self):
        """Display a beautiful, comprehensive help dialog for workflow JSON format"""
        # Create a new top-level window for the help dialog
        help_window = tk.Toplevel(self.root)
        help_window.title("Workflow JSON Format Guide")
        help_window.geometry("900x700")
        help_window.resizable(True, True)
        help_window.transient(self.root)
        help_window.grab_set()
        
        # Apply theme colors
        colors = self.themes[self.current_theme]
        help_window.configure(bg=colors["bg"])
        
        # Create a notebook for tabbed interface
        notebook = ttk.Notebook(help_window)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Style for text widgets
        text_bg = colors["widget_bg"]
        text_fg = colors["widget_fg"]
        
        # TAB 1: Overview
        overview_frame = ttk.Frame(notebook)
        notebook.add(overview_frame, text="Overview")
        
        overview_text = scrolledtext.ScrolledText(overview_frame, wrap=tk.WORD, bg=text_bg, fg=text_fg, 
                                                 insertbackground=text_fg)
        overview_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        overview_content = """
Workflow Structure
==================

A workflow is a JSON object that defines a sequence of steps to execute. Each workflow consists of:

• Metadata (name, description, author, etc.)
• Global settings (execution mode, timeouts, environment variables)
• A list of steps to execute

Basic Workflow Structure:
------------------------
{
  "name": "Workflow Name",
  "description": "Brief description",
  "version": "1.0",
  "author": "Your Name",
  "tags": ["tag1", "tag2"],
  "execution_mode": "sequential",  // or "parallel"
  "global_timeout": 3600,
  "global_env_vars": {},
  "steps": [...]
}

Key Concepts:
------------
1. Variables: Use {VARIABLE_NAME} syntax in commands
2. Dependencies: Control execution order between steps
3. Environment Variables: Set per-step or globally
4. File Management: Define inputs and outputs for each step
        """
        overview_text.insert(tk.END, overview_content)
        overview_text.config(state=tk.DISABLED)
        
        # TAB 2: Workflow Fields
        workflow_frame = ttk.Frame(notebook)
        notebook.add(workflow_frame, text="Workflow Fields")
        
        workflow_text = scrolledtext.ScrolledText(workflow_frame, wrap=tk.WORD, bg=text_bg, fg=text_fg, 
                                                 insertbackground=text_fg)
        workflow_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        workflow_content = """
Workflow-Level Fields
=====================

Required Fields:
----------------
• name (string): The name of your workflow
• steps (array): Array of step objects to execute

Optional Fields:
----------------
• description (string): Detailed description of the workflow
• version (string): Version number (default: "1.0")
• author (string): Creator of the workflow
• tags (array): List of tags for categorization
• execution_mode (string): "sequential" or "parallel" (default: "sequential")
• global_timeout (integer): Maximum execution time in seconds (default: 3600)
• global_env_vars (object): Environment variables available to all steps
• created_at (string): ISO timestamp (auto-generated)
• modified_at (string): ISO timestamp (auto-generated)

Example:
--------
{
  "name": "Subdomain Enumeration",
  "description": "Discover subdomains using multiple tools",
  "version": "1.0",
  "author": "Security Team",
  "tags": ["recon", "subdomain", "enumeration"],
  "execution_mode": "sequential",
  "global_timeout": 7200,
  "global_env_vars": {
    "TARGET": "example.com",
    "OUTPUT_DIR": "/tmp/recon"
  }
}
        """
        workflow_text.insert(tk.END, workflow_content)
        workflow_text.config(state=tk.DISABLED)
        
        # TAB 3: Step Fields
        step_frame = ttk.Frame(notebook)
        notebook.add(step_frame, text="Step Fields")
        
        step_text = scrolledtext.ScrolledText(step_frame, wrap=tk.WORD, bg=text_bg, fg=text_fg, 
                                             insertbackground=text_fg)
        step_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        step_content = """
Step Object Fields
==================

Required Fields:
----------------
• name (string): Descriptive name for the step
• command (string): Shell command to execute

Optional Fields:
----------------
• id (string): Unique identifier (auto-generated if not provided)
• description (string): Detailed explanation of what the step does
• working_directory (string): Directory to execute the command in
• environment_vars (object): Step-specific environment variables
• input_files (array): List of file paths required by this step
• output_files (array): List of file paths produced by this step
• timeout (integer): Maximum execution time in seconds (default: 300)
• retry_count (integer): Number of retry attempts on failure (default: 0)
• dependencies (array): List of step IDs that must complete before this one
• enabled (boolean): Whether to execute this step (default: true)
• step_type (string): Type of step - "shell", "python", or "docker" (default: "shell")
• custom_script (string): Custom code for python/docker steps
• notes (string): Additional notes about the step
• pos_x, pos_y (integers): Canvas position coordinates

Example Step:
-------------
{
  "name": "Subfinder Scan",
  "description": "Use subfinder to discover subdomains",
  "command": "subfinder -d {TARGET} -o {OUTPUT_DIR}/subfinder.txt",
  "working_directory": "{OUTPUT_DIR}",
  "environment_vars": {
    "SUBFINDER_TIMEOUT": "300"
  },
  "input_files": [],
  "output_files": ["{OUTPUT_DIR}/subfinder.txt"],
  "timeout": 600,
  "retry_count": 1,
  "dependencies": [],
  "enabled": true,
  "step_type": "shell",
  "notes": "Requires subfinder to be installed"
}
        """
        step_text.insert(tk.END, step_content)
        step_text.config(state=tk.DISABLED)
        
        # TAB 4: Complete Example
        example_frame = ttk.Frame(notebook)
        notebook.add(example_frame, text="Complete Example")
        
        example_text = scrolledtext.ScrolledText(example_frame, wrap=tk.WORD, bg=text_bg, fg=text_fg, 
                                                insertbackground=text_fg)
        example_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        example_content = """
Complete Workflow Example
=========================

{
  "name": "Web Application Recon",
  "description": "Comprehensive web application reconnaissance workflow",
  "version": "1.0",
  "author": "Bug Bounty Hunter",
  "tags": ["web", "recon", "enumeration"],
  "execution_mode": "sequential",
  "global_timeout": 10800,
  "global_env_vars": {
    "TARGET": "example.com",
    "OUTPUT_DIR": "/tmp/web_recon"
  },
  "steps": [
    {
      "id": "step1",
      "name": "Subdomain Enumeration",
      "description": "Discover subdomains using subfinder",
      "command": "subfinder -d {TARGET} -o {OUTPUT_DIR}/subdomains.txt",
      "working_directory": "{OUTPUT_DIR}",
      "environment_vars": {},
      "input_files": [],
      "output_files": ["{OUTPUT_DIR}/subdomains.txt"],
      "timeout": 600,
      "retry_count": 1,
      "dependencies": [],
      "enabled": true,
      "step_type": "shell",
      "custom_script": "",
      "notes": "Requires subfinder tool",
      "pos_x": 50,
      "pos_y": 50
    },
    {
      "id": "step2",
      "name": "HTTP Probing",
      "description": "Check which subdomains are alive",
      "command": "httpx -l {OUTPUT_DIR}/subdomains.txt -o {OUTPUT_DIR}/alive.txt",
      "working_directory": "{OUTPUT_DIR}",
      "environment_vars": {},
      "input_files": ["{OUTPUT_DIR}/subdomains.txt"],
      "output_files": ["{OUTPUT_DIR}/alive.txt"],
      "timeout": 900,
      "retry_count": 1,
      "dependencies": ["step1"],
      "enabled": true,
      "step_type": "shell",
      "custom_script": "",
      "notes": "Requires httpx tool",
      "pos_x": 300,
      "pos_y": 50
    },
    {
      "id": "step3",
      "name": "Screenshot Capture",
      "description": "Take screenshots of alive subdomains",
      "command": "aquatone -hosts {OUTPUT_DIR}/alive.txt -out {OUTPUT_DIR}/aquatone",
      "working_directory": "{OUTPUT_DIR}",
      "environment_vars": {},
      "input_files": ["{OUTPUT_DIR}/alive.txt"],
      "output_files": ["{OUTPUT_DIR}/aquatone"],
      "timeout": 1200,
      "retry_count": 0,
      "dependencies": ["step2"],
      "enabled": true,
      "step_type": "shell",
      "custom_script": "",
      "notes": "Requires aquatone tool",
      "pos_x": 550,
      "pos_y": 50
    }
  ]
}
        """
        example_text.insert(tk.END, example_content)
        example_text.config(state=tk.DISABLED)
        
        # TAB 5: Tips & Best Practices
        tips_frame = ttk.Frame(notebook)
        notebook.add(tips_frame, text="Tips & Best Practices")
        
        tips_text = scrolledtext.ScrolledText(tips_frame, wrap=tk.WORD, bg=text_bg, fg=text_fg, 
                                             insertbackground=text_fg)
        tips_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        tips_content = """
Tips & Best Practices
=====================

1. Variable Usage:
   • Use {VARIABLE_NAME} syntax for dynamic values
   • Define global variables in global_env_vars
   • Use step-specific variables in environment_vars

2. Dependencies:
   • Use step IDs in dependencies array
   • Ensure no circular dependencies
   • Sequential mode executes steps in order
   • Parallel mode executes independent steps concurrently

3. Error Handling:
   • Set appropriate timeout values
   • Use retry_count for flaky steps
   • Disable experimental steps with enabled: false
   • Add notes for troubleshooting

4. File Management:
   • Specify input_files for dependency tracking
   • List output_files for cleanup/reference
   • Use consistent directory structure

5. Organization:
   • Use descriptive names and descriptions
   • Group related steps together
   • Add tags for categorization
   • Include version information

6. Security:
   • Avoid hardcoding sensitive information
   • Use environment variables for secrets
   • Validate file paths
   • Limit working directories

7. Testing:
   • Use dry run feature to validate workflows
   • Test with simple commands first
   • Validate JSON syntax before saving
   • Use templates for common workflows
        """
        tips_text.insert(tk.END, tips_content)
        tips_text.config(state=tk.DISABLED)
        
        # Add a close button
        button_frame = ttk.Frame(help_window)
        button_frame.pack(fill=tk.X, padx=10, pady=5)
        
        close_btn = ttk.Button(button_frame, text="Close", command=help_window.destroy)
        close_btn.pack(side=tk.RIGHT)

    def on_workflow_name_changed(self, *args):
        self.current_workflow.name = self.workflow_name_var.get()
    
    def on_workflow_desc_changed(self, *args):
        self.current_workflow.description = self.workflow_desc_var.get()

    def on_global_vars_changed(self, *args):
        try:
            vars_text = self.global_vars_text.get("1.0", tk.END).strip()
            if not vars_text:
                self.current_workflow.global_env_vars = {}
                return

            lines = vars_text.split('\n')
            global_vars = {}
            for line in lines:
                if '=' in line:
                    key, value = line.split('=', 1)
                    global_vars[key.strip()] = value.strip()
            self.current_workflow.global_env_vars = global_vars
            self.global_vars_text.edit_modified(False) # Reset modified flag
        except Exception as e:
            logger.error(f"Error parsing global variables: {e}")
    
    def update_workflow_display(self):
        """Update the enhanced workflow display with modern metrics"""
        self.workflow_name_var.set(self.current_workflow.name)
        self.workflow_desc_var.set(self.current_workflow.description)
        vars_text = "\n".join([f"{k}={v}" for k, v in self.current_workflow.global_env_vars.items()])
        self.global_vars_text.delete("1.0", tk.END)
        self.global_vars_text.insert("1.0", vars_text)
        self.global_vars_text.edit_modified(False)
        self.canvas.render_workflow(self.current_workflow)
        
        # Update modern metrics
        self.update_workflow_metrics()
        
        # Update status indicators
        self.update_status_indicators()
        
        # Update recommendations based on current context
        if self.adaptive_interface_enabled:
            current_context = self._determine_current_context()
            self._update_recommendations_panel(current_context)

    def update_workflow_metrics(self):
        """Update workflow metrics in the analytics tab"""
        step_count = len(self.current_workflow.steps)
        deps_count = sum(len(step.dependencies) for step in self.current_workflow.steps)
        
        # Update metrics labels
        if hasattr(self, 'steps_count_label'):
            self.steps_count_label.config(text=str(step_count))
        if hasattr(self, 'deps_count_label'):
            self.deps_count_label.config(text=str(deps_count))
        
        # Calculate complexity
        if hasattr(self, 'complexity_label'):
            if step_count == 0:
                complexity = "Empty"
                color = "gray"
            elif step_count <= 3 and deps_count <= 2:
                complexity = "Simple"
                color = "green"
            elif step_count <= 10 and deps_count <= 8:
                complexity = "Moderate"
                color = "orange"
            else:
                complexity = "Complex"
                color = "red"
            
            self.complexity_label.config(text=complexity, foreground=color)
        
        # Update statistics
        if hasattr(self, 'stats_text'):
            self.stats_text.config(state=tk.NORMAL)
            self.stats_text.delete("1.0", tk.END)
            
            stats_content = f"""📋 Workflow Statistics:

Steps: {step_count}
Dependencies: {deps_count}
Complexity: {complexity}

🔄 Recent Activity:
• Last modified: {datetime.now().strftime('%Y-%m-%d %H:%M')}
• Steps created: {step_count}
• Average dependencies per step: {deps_count/max(1, step_count):.1f}

💡 Optimization Suggestions:
"""
            if step_count > 5 and deps_count / max(1, step_count) > 2:
                stats_content += "• Consider simplifying dependencies\n"
            if step_count > 10:
                stats_content += "• Consider breaking into smaller workflows\n"
            if deps_count == 0 and step_count > 1:
                stats_content += "• Consider adding step dependencies for order\n"
            
            self.stats_text.insert("1.0", stats_content)
            self.stats_text.config(state=tk.DISABLED)

    def update_status_indicators(self):
        """Update status indicators in the modern status bar"""
        if hasattr(self, 'theme_indicator'):
            self.theme_indicator.config(text=self.current_theme.replace('_', ' ').title())
        
        if hasattr(self, 'animation_indicator'):
            if self.animation_enabled:
                self.animation_indicator.config(text="⚡ Animations", foreground="blue")
            else:
                self.animation_indicator.config(text="⚡ Animations", foreground="gray")
        
        if hasattr(self, 'adaptive_indicator'):
            if self.adaptive_interface_enabled:
                self.adaptive_indicator.config(text="🧠 Neural UI", foreground="purple")
            else:
                self.adaptive_indicator.config(text="🧠 Neural UI", foreground="gray")
        
        if hasattr(self, 'workflow_status_label'):
            if len(self.current_workflow.steps) == 0:
                self.workflow_status_label.config(text="● Empty", foreground="gray")
            elif any(not step.enabled for step in self.current_workflow.steps):
                self.workflow_status_label.config(text="● Partial", foreground="orange") 
            else:
                self.workflow_status_label.config(text="● Ready", foreground="green")
    
    def add_step(self):
        """Add a new step to the workflow"""
        new_step = WorkflowStep(name=f"Step {len(self.current_workflow.steps) + 1}")
        editor = WorkflowEditor(self.root, new_step, self.current_workflow)
        self.root.wait_window(editor)
        
        if new_step.name:
            self.current_workflow.steps.append(new_step)
            self.update_workflow_display()
            # Track this interaction
            self.track_user_interaction("step_added", new_step.name)
    
    def edit_step(self, step_id: Optional[str] = None):
        """Edit selected step"""
        if not step_id: step_id = self.selected_step_id
        if not step_id:
            self.show_warning("No Selection", "Please select a step to edit")
            return
        
        step = next((s for s in self.current_workflow.steps if s.id == step_id), None)
        if step:
            editor = WorkflowEditor(self.root, step, self.current_workflow)
            self.root.wait_window(editor)
            self.update_workflow_display()
    
    def delete_step(self):
        """Delete selected step"""
        if not self.selected_step_id:
            self.show_warning("No Selection", "Please select a step to delete")
            return
        
        step_id = self.selected_step_id
        if messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this step?", parent=self.root):
            self.current_workflow.steps = [s for s in self.current_workflow.steps if s.id != step_id]
            for s in self.current_workflow.steps:
                if step_id in s.dependencies:
                    s.dependencies.remove(step_id)
            self.update_workflow_display()

    def delete_selected_steps(self):
        """Delete all selected steps."""
        if not self.canvas.selected_node_ids:
            self.show_warning("No Selection", "Please select steps to delete")
            return

        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete {len(self.canvas.selected_node_ids)} steps?", parent=self.root):
            for step_id in list(self.canvas.selected_node_ids):
                self.current_workflow.steps = [s for s in self.current_workflow.steps if s.id != step_id]
                for s in self.current_workflow.steps:
                    if step_id in s.dependencies:
                        s.dependencies.remove(step_id)
            self.canvas.selected_node_ids.clear()
            self.update_workflow_display()

    def toggle_selected_steps_enabled(self):
        """Toggle the enabled state of all selected steps."""
        if not self.canvas.selected_node_ids:
            self.show_warning("No Selection", "Please select steps to toggle")
            return

        for step_id in self.canvas.selected_node_ids:
            self.canvas.toggle_step_enabled(step_id)

    def duplicate_step(self, step_id: str):
        """Duplicate the selected step."""
        original_step = next((s for s in self.current_workflow.steps if s.id == step_id), None)
        if not original_step:
            return

        new_step = copy.deepcopy(original_step)
        new_step.id = str(uuid.uuid4())
        new_step.name = f"Copy of {original_step.name}"
        new_step.pos_x += 40
        new_step.pos_y += 40

        self.current_workflow.steps.append(new_step)
        self.update_workflow_display()

    def run_from_step(self, step_id: str):
        """Run the workflow starting from a specific step."""
        try:
            start_index = next(i for i, s in enumerate(self.current_workflow.steps) if s.id == step_id)
        except StopIteration:
            self.show_error("Step Not Found", f"Could not find step with ID {step_id} to run from.")
            return

        # Create a new workflow with a subset of steps
        run_workflow = copy.deepcopy(self.current_workflow)
        run_workflow.steps = self.current_workflow.steps[start_index:]

        # Clear dependencies for the first step
        if run_workflow.steps:
            run_workflow.steps[0].dependencies = []

        self.run_workflow(dry_run=False, workflow=run_workflow)
    
    def new_workflow(self):
        """Create a new workflow"""
        if messagebox.askyesno("New Workflow", "Are you sure? Unsaved changes will be lost.", parent=self.root):
            self.current_workflow = Workflow()
            self.current_filepath = None
            self.update_workflow_display()
            self.clear_log()
    
    def open_workflow(self):
        """Open workflow from file"""
        filename = filedialog.askopenfilename(
            title="Open Workflow",
            filetypes=[("JSON files", "*.json"), ("YAML files", "*.yaml"), ("All files", "*.* ")],
            parent=self.root
        )
        if filename:
            try:
                with open(filename, 'r') as f:
                    data = yaml.safe_load(f) if filename.endswith(('.yaml', '.yml')) else json.load(f)
                self.current_workflow = Workflow.from_dict(data)
                self.current_filepath = filename
                self.update_workflow_display()
                self.clear_log()
                self.show_info("Success", "Workflow loaded successfully")
            except Exception as e:
                self.show_error("Load Error", f"Failed to load workflow: {e}")
    
    def save_workflow(self):
        """Save current workflow"""
        if not self.current_filepath:
            return self.save_workflow_as()

        try:
            data = self.current_workflow.to_dict()
            with open(self.current_filepath, 'w') as f:
                if self.current_filepath.endswith(('.yaml', '.yml')):
                    yaml.dump(data, f, default_flow_style=False)
                else:
                    json.dump(data, f, indent=2)
            self.last_saved_label.config(text=f"Last saved: {datetime.now().strftime('%H:%M:%S')}")
            self.show_info("Success", "Workflow saved successfully")
        except Exception as e:
            self.show_error("Save Error", f"Failed to save workflow: {e}")
    
    def save_workflow_as(self):
        """Save current workflow to a new file"""
        filename = filedialog.asksaveasfilename(
            title="Save Workflow As",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("YAML files", "*.yaml")],
            parent=self.root
        )
        if filename:
            self.current_filepath = filename
            self.save_workflow()
    
    def load_template(self, template: Workflow):
        """Load a workflow template"""
        if messagebox.askyesno("Load Template", f"Load template '{template.name}'? Unsaved changes will be lost.", parent=self.root):
            new_workflow = Workflow.from_dict(template.to_dict())
            
            id_map = {step.id: str(uuid.uuid4()) for step in new_workflow.steps}
            new_workflow.id = str(uuid.uuid4())
            for step in new_workflow.steps:
                step.id = id_map.get(step.id, str(uuid.uuid4()))
                step.dependencies = [id_map[dep_id] for dep_id in step.dependencies if dep_id in id_map]

            self.current_workflow = new_workflow
            self.update_workflow_display()
            self.clear_log()
            # Track this interaction
            self.track_user_interaction("template_used", template.name)
    
    def parse_variables(self) -> Dict[str, str]:
        """Parse variables from the variables text field"""
        try:
            return {k.strip(): v.strip() for line in self.variables_text.get("1.0", tk.END).strip().split("\n") if "=" in line for k, v in [line.split("=", 1)]}
        except Exception as e:
            self.show_error("Variable Parse Error", f"Failed to parse variables: {e}")
            return {}
    
    def run_workflow(self, dry_run: bool, workflow: Optional[Workflow] = None):
        if workflow is None:
            workflow = self.current_workflow

        if not workflow.steps:
            self.show_warning("No Steps", "Workflow has no steps to execute")
            return
        
        if not dry_run and not messagebox.askyesno("Execute Workflow", "Are you sure you want to execute this workflow?", parent=self.root):
            return
            
        self.update_workflow_display()
        variables = self.parse_variables()
        self.runner = WorkflowRunner(dry_run=dry_run)
        self.runner.set_status_callback(self.on_step_status_update)
        self.runner.set_animation_callback(self.on_step_animation_update)
        
        # Start animation if enabled
        if self.animation_enabled and self.canvas:
            self.canvas.start_animation()
        
        def run_in_thread():
            mode = "Dry run" if dry_run else "Execution"
            try:
                self.log_message(f"Starting workflow {mode.lower()}...")
                results = self.runner.execute_workflow(workflow, workflow.global_env_vars, variables)
                self.display_results(results)
                self.log_message(f"Workflow {mode.lower()} completed")
            except Exception as e:
                self.log_message(f"Workflow {mode.lower()} failed: {e}")
                self.show_error(f"Workflow {mode} Error", f"Workflow {mode.lower()} failed: {e}")
        
        threading.Thread(target=run_in_thread, daemon=True).start()

    def dry_run_workflow(self):
        self.run_workflow(dry_run=True, workflow=self.current_workflow)
    
    def execute_workflow(self):
        self.run_workflow(dry_run=False, workflow=self.current_workflow)
        
    def on_step_status_update(self, step_id: Optional[str], status: Optional[StepStatus], message: str):
        """Callback to update UI on step status change."""
        self.log_message(message)
        if step_id and status:
            self.canvas.update_node_status(step_id, status)
        self.root.update_idletasks()

    def abort_execution(self):
        """Abort current execution"""
        if self.runner.running:
            self.runner.abort()
            self.log_message("Execution aborted by user")
            
        # Stop animation when execution is aborted
        if self.canvas and self.animation_enabled:
            self.canvas.stop_animation()

    def restart_application(self):
        """Restart the application."""
        python = sys.executable
        os.execl(python, python, *sys.argv)
    
    def toggle_animation(self):
        """Toggle the neural network animation on/off"""
        self.animation_enabled = not self.animation_enabled
        if not self.animation_enabled and self.canvas:
            self.canvas.stop_animation()
        # Track this interaction
        self.track_user_interaction("ui_element_used", "toggle_animation", "general")
        # Save the setting
        self.save_settings()
    
    def toggle_adaptive_interface(self):
        """Toggle the adaptive neural interface on/off"""
        self.adaptive_interface_enabled = not self.adaptive_interface_enabled
        # Track this interaction
        self.track_user_interaction("ui_element_used", "toggle_adaptive_interface", "general")
        # Save the setting
        self.save_settings()
    
    def display_results(self, results: Dict[str, ExecutionResult]):
        """Display execution results in the log"""
        # Stop animation when execution is complete
        if self.canvas and self.animation_enabled:
            self.canvas.stop_animation()
            
        self.log_message("\n=== Execution Results ===")
        for step_id, result in results.items():
            step_name = next((s.name for s in self.current_workflow.steps if s.id == step_id), "Unknown")
            self.log_message(f"Step: {step_name} | Status: {result.status.value} | Time: {result.execution_time:.2f}s")
            if result.stdout:
                self.log_message(f"  Output: {result.stdout[:200].strip()}{'...' if len(result.stdout) > 200 else ''}")
            if result.stderr:
                self.log_message(f"  Error: {result.stderr[:200].strip()}{'...' if len(result.stderr) > 200 else ''}")
            if result.error_message:
                self.log_message(f"  Info: {result.error_message}")
    
    def log_message(self, message: str):
        """Add message to the execution log"""
        def append():
            self.log_text.config(state=tk.NORMAL)
            self.log_text.insert(tk.END, f"[{datetime.now().strftime('%H:%M:%S')}] {message}\n")
            self.log_text.see(tk.END)
            self.log_text.config(state=tk.DISABLED)
        self.root.after(0, append)
    
    def clear_log(self):
        """Clear the execution log"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)
        
        # Stop animation when clearing the log
        if self.canvas and self.animation_enabled:
            self.canvas.stop_animation()
    
    def run(self):
        """Start the application"""
        self.root.wait_window(self.loading_screen.root) # Wait for loading screen to close
        self.root.deiconify() # Show the main window
        self.root.mainloop()