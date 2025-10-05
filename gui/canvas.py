"""
Workflow canvas for the Workflow Generator application.
Contains the WorkflowCanvas and WorkflowCanvasNode classes.
"""

import tkinter as tk
from typing import Dict, List, Optional, Any
import random
import uuid
import math

from models import WorkflowStep, Workflow, StepStatus, Particle


class WorkflowCanvasNode:
    """Represents a node on the visual workflow designer canvas with enhanced visual effects."""
    def __init__(self, canvas: 'WorkflowCanvas', step: WorkflowStep):
        self.canvas = canvas
        self.step = step
        self.width = 200
        self.height = 80
        
        # Get colors from either new theme system or legacy system
        colors = self._get_theme_colors()
        effects = self._get_theme_effects()
        
        # Create enhanced node with rounded corners effect using multiple overlapping rectangles
        self.shadow_id = None
        self.glow_id = None
        
        # Create shadow effect
        if effects.get("elevation_shadows", False):
            self.shadow_id = self.canvas.create_rectangle(
                self.step.pos_x + 3, self.step.pos_y + 3, 
                self.step.pos_x + self.width + 3, self.step.pos_y + self.height + 3,
                fill="#000000", outline="", stipple="gray50", tags="node_shadow"
            )
        
        # Create main node with gradient effect simulation
        self.rect_id = self.canvas.create_rectangle(
            self.step.pos_x, self.step.pos_y, self.step.pos_x + self.width, self.step.pos_y + self.height,
            fill=colors["node_pending"], outline=colors["node_outline"], width=3, tags="node"
        )
        
        # Create glow effect
        if effects.get("glow_intensity", 0) > 0:
            self.glow_id = self.canvas.create_rectangle(
                self.step.pos_x - 2, self.step.pos_y - 2, 
                self.step.pos_x + self.width + 2, self.step.pos_y + self.height + 2,
                fill="", outline=colors.get("glow_primary", colors["node_outline"]), 
                width=1, tags="node_glow"
            )
        
        # Create status indicator
        self.status_indicator_id = self.canvas.create_oval(
            self.step.pos_x + self.width - 15, self.step.pos_y + 5,
            self.step.pos_x + self.width - 5, self.step.pos_y + 15,
            fill=colors["node_pending"], outline=colors["node_outline"], width=1, tags="status_indicator"
        )
        
        # Enhanced text with better positioning
        self.text_id = self.canvas.create_text(
            self.step.pos_x + self.width / 2, self.step.pos_y + self.height / 2 - 5,
            text=self.step.name, width=self.width - 20, tags="node_text", 
            fill=colors["node_text"], font=("Segoe UI", 10, "bold")
        )
        
        # Add step type indicator
        self.type_text_id = self.canvas.create_text(
            self.step.pos_x + self.width / 2, self.step.pos_y + self.height - 15,
            text=getattr(self.step, 'step_type', 'shell').upper(), tags="node_type_text", 
            fill=colors.get("accent", colors["node_text"]), font=("Segoe UI", 8)
        )
        
        # Bind events to all visual elements
        for element_id in [self.rect_id, self.text_id, self.type_text_id, self.status_indicator_id]:
            self.canvas.tag_bind(element_id, "<ButtonPress-1>", self.on_press)
            self.canvas.tag_bind(element_id, "<B1-Motion>", self.on_drag)
            self.canvas.tag_bind(element_id, "<Double-Button-1>", self.on_double_click)
            self.canvas.tag_bind(element_id, "<Enter>", self.on_hover_enter)
            self.canvas.tag_bind(element_id, "<Leave>", self.on_hover_leave)
        
        self._drag_data = {"x": 0, "y": 0}
        self._hover_effect_active = False
        self.update_enabled_state()

    def _get_theme_effects(self):
        """Get theme effects from either new theme system or legacy system"""
        if hasattr(self.canvas.app, 'theme_manager') and self.canvas.app.current_theme in self.canvas.app.theme_manager.get_theme_names():
            return self.canvas.app.theme_manager.get_effects(self.canvas.app.current_theme)
        else:
            return {}

    def on_hover_enter(self, event):
        """Handle mouse hover enter with visual feedback"""
        if not self._hover_effect_active:
            self._hover_effect_active = True
            colors = self._get_theme_colors()
            
            # Enhance node appearance on hover
            self.canvas.itemconfig(self.rect_id, outline=colors.get("highlight", colors["node_outline"]), width=4)
            
            # Add pulsing glow effect if supported
            if self.glow_id:
                self.canvas.itemconfig(self.glow_id, outline=colors.get("glow_primary", colors["node_outline"]))
                self._start_pulse_animation()

    def on_hover_leave(self, event):
        """Handle mouse hover leave"""
        if self._hover_effect_active:
            self._hover_effect_active = False
            self.update_enabled_state()  # Reset to normal appearance
            self._stop_pulse_animation()

    def _start_pulse_animation(self):
        """Start subtle pulsing animation"""
        if hasattr(self.canvas.app, 'animation_enabled') and self.canvas.app.animation_enabled:
            self._pulse_step = 0
            self._pulse_animation()

    def _pulse_animation(self):
        """Animate pulsing glow effect"""
        if not self._hover_effect_active or not self.glow_id:
            return
            
        import math
        self._pulse_step += 0.2
        
        # Calculate pulsing intensity
        intensity = (math.sin(self._pulse_step) + 1) / 2  # 0 to 1
        width = int(1 + intensity * 3)  # 1 to 4
        
        colors = self._get_theme_colors()
        self.canvas.itemconfig(self.glow_id, width=width)
        
        # Continue animation
        if self._hover_effect_active:
            self.canvas.after(50, self._pulse_animation)

    def _stop_pulse_animation(self):
        """Stop pulsing animation"""
        self._pulse_step = 0

    def _get_theme_colors(self):
        """Get theme colors from either new theme system or legacy system"""
        if hasattr(self.canvas.app, 'theme_manager') and self.canvas.app.current_theme in self.canvas.app.theme_manager.get_theme_names():
            return self.canvas.app.theme_manager.get_colors(self.canvas.app.current_theme)
        else:
            return self.canvas.app.themes[self.canvas.app.current_theme]

    def update_enabled_state(self):
        """Update the visual state of the node based on its enabled status."""
        colors = self._get_theme_colors()
        if self.step.enabled:
            self.canvas.itemconfig(self.rect_id, outline=colors["node_outline"], width=3)
            self.canvas.itemconfig(self.text_id, fill=colors["node_text"])
            self.canvas.itemconfig(self.type_text_id, fill=colors.get("accent", colors["node_text"]))
        else:
            self.canvas.itemconfig(self.rect_id, outline="grey", dash=(4, 4), width=2)
            self.canvas.itemconfig(self.text_id, fill="#888888")
            self.canvas.itemconfig(self.type_text_id, fill="#666666")

    def on_press(self, event):
        self._drag_data["x"] = self.canvas.canvasx(event.x)
        self._drag_data["y"] = self.canvas.canvasy(event.y)
        self.canvas.select_node(self.step.id, event.state & 0x0004) # Check for Control key

    def on_drag(self, event):
        dx = self.canvas.canvasx(event.x) - self._drag_data["x"]
        dy = self.canvas.canvasy(event.y) - self._drag_data["y"]

        for node_id in self.canvas.selected_node_ids:
            node = self.canvas.nodes[node_id]
            # Move all visual elements
            for element_id in [node.rect_id, node.text_id, node.type_text_id, node.status_indicator_id]:
                self.canvas.move(element_id, dx, dy)
            
            # Move shadow and glow effects if they exist
            if hasattr(node, 'shadow_id') and node.shadow_id:
                self.canvas.move(node.shadow_id, dx, dy)
            if hasattr(node, 'glow_id') and node.glow_id:
                self.canvas.move(node.glow_id, dx, dy)
                
            node.step.pos_x += dx
            node.step.pos_y += dy
            # Update original coordinates for proper zooming
            self.canvas.update_original_coords_for_node(node.step.id)

        self._drag_data["x"] = self.canvas.canvasx(event.x)
        self._drag_data["y"] = self.canvas.canvasy(event.y)
        self.canvas.update_scroll_region()

    def on_double_click(self, event):
        self.canvas.app.edit_step(self.step.id)

    def update_status(self, status: StepStatus):
        colors = self._get_theme_colors()
        effects = self._get_theme_effects()
            
        color_map = {
            StepStatus.PENDING: colors["node_pending"], 
            StepStatus.RUNNING: colors["node_running"],
            StepStatus.SUCCESS: colors["node_success"], 
            StepStatus.FAILED: colors["node_failed"],
            StepStatus.SKIPPED: colors["node_skipped"], 
            StepStatus.TIMEOUT: colors["node_timeout"]
        }
        
        new_color = color_map.get(status, colors["canvas_bg"])
        self.canvas.itemconfig(self.rect_id, fill=new_color)
        self.canvas.itemconfig(self.status_indicator_id, fill=new_color)
        
        # Add status-based glow effect
        if self.glow_id and effects.get("glow_intensity", 0) > 0:
            if status == StepStatus.RUNNING:
                self.canvas.itemconfig(self.glow_id, outline=colors["node_running"])
                self._start_running_animation()
            elif status == StepStatus.SUCCESS:
                self.canvas.itemconfig(self.glow_id, outline=colors["node_success"])
            elif status == StepStatus.FAILED:
                self.canvas.itemconfig(self.glow_id, outline=colors["node_failed"])
        
    def _start_running_animation(self):
        """Start running animation for active nodes"""
        if hasattr(self.canvas.app, 'animation_enabled') and self.canvas.app.animation_enabled:
            self._running_step = 0
            self._running_animation()

    def _running_animation(self):
        """Animate running nodes with pulsing effect"""
        if not hasattr(self, '_running_step'):
            return
            
        import math
        self._running_step += 0.3
        
        # Calculate pulsing intensity
        intensity = (math.sin(self._running_step) + 1) / 2  # 0 to 1
        width = int(2 + intensity * 4)  # 2 to 6
        
        colors = self._get_theme_colors()
        if self.glow_id:
            self.canvas.itemconfig(self.glow_id, width=width)
        
        # Continue animation if still running
        current_status = getattr(self.step, 'status', StepStatus.PENDING)
        if current_status == StepStatus.RUNNING:
            self.canvas.after(100, self._running_animation)
        
    def update_text(self):
        self.canvas.itemconfig(self.text_id, text=self.step.name)
        self.canvas.itemconfig(self.type_text_id, text=getattr(self.step, 'step_type', 'shell').upper())


class WorkflowCanvas(tk.Canvas):
    """A drag-and-drop canvas for designing workflows."""

    def zoom_in(self):
        self.zoom(1.1)

    def zoom_out(self):
        self.zoom(0.9)

    def reset_zoom(self):
        self.zoom_factor = 1.0
        self.rescale_canvas()

    def zoom(self, event_or_factor):
        if isinstance(event_or_factor, float):
            factor = event_or_factor
        else: # Mouse wheel event
            if event_or_factor.delta > 0:
                factor = 1.1
            else:
                factor = 0.9
        
        self.zoom_factor *= factor
        self.rescale_canvas()

    def rescale_canvas(self):
        for item_id, original_coords in self.original_coords.items():
            new_coords = [c * self.zoom_factor for c in original_coords]
            self.coords(item_id, *new_coords)

            if "node_text" in self.gettags(item_id):
                font_size = int(10 * self.zoom_factor)
                if font_size < 1:
                    font_size = 1
                self.itemconfig(item_id, font=("Courier", font_size))

    def update_original_coords_for_node(self, step_id):
        """Update original coordinates for a node after it has been moved."""
        if step_id not in self.nodes:
            return
            
        node = self.nodes[step_id]
        
        # Update rectangle coordinates
        rect_coords = self.coords(node.rect_id)
        self.original_coords[node.rect_id] = tuple(rect_coords)
        
        # Update text coordinates
        text_coords = self.coords(node.text_id)
        self.original_coords[node.text_id] = tuple(text_coords)
        
        # Update connection coordinates
        self.update_connections_for_node(step_id)

    def update_all_original_coords(self):
        """Update original coordinates for all nodes and connections."""
        # Update node coordinates
        for step_id, node in self.nodes.items():
            self.original_coords[node.rect_id] = (
                node.step.pos_x, 
                node.step.pos_y, 
                node.step.pos_x + node.width, 
                node.step.pos_y + node.height
            )
            self.original_coords[node.text_id] = (
                node.step.pos_x + node.width / 2, 
                node.step.pos_y + node.height / 2
            )
        
        # Update connection coordinates
        for step in self.app.current_workflow.steps:
            if step.id not in self.nodes: 
                continue
            for dep_id in step.dependencies:
                if dep_id in self.nodes:
                    # We need to find the connection line and update its coordinates
                    from_node = self.nodes[dep_id]
                    to_node = self.nodes[step.id]
                    line_coords = (
                        from_node.step.pos_x + from_node.width, from_node.step.pos_y + from_node.height / 2,
                        to_node.step.pos_x, to_node.step.pos_y + to_node.height / 2
                    )
                    # Find the line in our connections
                    for conn_id in self.connections:
                        tags = self.gettags(conn_id)
                        if f"conn-from-{dep_id}" in tags and f"conn-to-{step.id}" in tags:
                            self.original_coords[conn_id] = line_coords
                            break

    def __init__(self, parent, app):
        # Get colors from either new theme system or legacy system
        if hasattr(app, 'theme_manager') and app.current_theme in app.theme_manager.get_theme_names():
            colors = app.theme_manager.get_colors(app.current_theme)
        else:
            colors = app.themes[app.current_theme]
            
        super().__init__(parent, bg=colors["canvas_bg"], highlightthickness=0)
        self.app = app
        self.nodes: Dict[str, WorkflowCanvasNode] = {}
        self.connections = []
        self.selected_node_id: Optional[str] = None
        self.selected_node_ids: set[str] = set()
        
        # Enhanced particle animation system
        self.particles: Dict[str, 'Particle'] = {}
        self.particle_items: Dict[str, int] = {}  # particle_id -> canvas_item_id
        self.animation_running = False
        self.animation_job = None
        self.particle_trails: Dict[str, List] = {}  # Store particle trails for advanced effects
        
        # Visual effects system
        self.background_grid_enabled = True
        self.background_pattern_id = None
        self.floating_particles = []  # Ambient floating particles
        self.connection_animations = {}  # Store active connection animations
        
        self.connection_start_node = None
        self.connection_preview_line = None
        self.zoom_factor = 1.0
        self.original_coords = {}

        # Enhanced event bindings
        self.bind("<Shift-ButtonPress-1>", self.start_connection)
        self.bind("<Shift-B1-Motion>", self.draw_connection_preview)
        self.bind("<Shift-ButtonRelease-1>", self.end_connection)
        self.bind("<Control-MouseWheel>", self.zoom)
        self.bind("<Button-3>", self.show_context_menu)
        self.bind("<Motion>", self.on_mouse_motion)
        self.bind("<Configure>", self.on_canvas_configure)
        
        # Initialize visual effects
        self.setup_background_effects()
        self.create_ambient_particles()
        
    def setup_background_effects(self):
        """Setup beautiful background visual effects"""
        colors = self._get_theme_colors()
        effects = self._get_theme_effects()
        
        # Create subtle grid pattern
        if self.background_grid_enabled and effects.get("grid_lines"):
            self.create_background_grid()
        
        # Create animated background if theme supports it
        theme_name = getattr(self.app, 'current_theme', 'light')
        if theme_name in ['neon_synthwave', 'quantum_glow']:
            self.create_animated_background()

    def create_background_grid(self):
        """Create a subtle grid pattern background"""
        colors = self._get_theme_colors()
        grid_color = colors.get("grid_lines", "#333333")
        
        # Create grid lines every 50 pixels
        width = self.winfo_width() if self.winfo_width() > 1 else 1200
        height = self.winfo_height() if self.winfo_height() > 1 else 800
        
        # Vertical lines
        for x in range(0, width, 50):
            self.create_line(x, 0, x, height, fill=grid_color, width=1, tags="bg_grid")
        
        # Horizontal lines
        for y in range(0, height, 50):
            self.create_line(0, y, width, y, fill=grid_color, width=1, tags="bg_grid")

    def create_animated_background(self):
        """Create animated background effects for special themes"""
        if not getattr(self.app, 'animation_enabled', False):
            return
            
        theme_name = getattr(self.app, 'current_theme', 'light')
        
        if theme_name == 'neon_synthwave':
            self.create_scan_lines()
        elif theme_name == 'quantum_glow':
            self.create_quantum_field()

    def create_scan_lines(self):
        """Create retro scan line effect for synthwave theme"""
        colors = self._get_theme_colors()
        
        # Create horizontal scan lines
        width = self.winfo_width() if self.winfo_width() > 1 else 1200
        height = self.winfo_height() if self.winfo_height() > 1 else 800
        
        for y in range(0, height, 4):
            self.create_line(0, y, width, y, fill=colors.get("neon_cyan", "#00ffff"), 
                           width=1, tags="scan_lines")

    def create_quantum_field(self):
        """Create quantum field effect with floating particles"""
        colors = self._get_theme_colors()
        
        # Create quantum dots
        for _ in range(20):
            x = random.randint(50, 1150)
            y = random.randint(50, 750)
            size = random.randint(2, 6)
            
            dot = self.create_oval(x, y, x + size, y + size,
                                 fill=colors.get("particle_trail", "#00ff7f"),
                                 outline="", tags="quantum_dots")
            self.floating_particles.append(dot)

    def create_ambient_particles(self):
        """Create subtle ambient floating particles"""
        if not getattr(self.app, 'animation_enabled', False):
            return
            
        colors = self._get_theme_colors()
        effects = self._get_theme_effects()
        
        # Create ambient particles based on particle density setting
        particle_count = int(10 * effects.get("particle_density", 0.5))
        
        for _ in range(particle_count):
            x = random.randint(50, 1150)
            y = random.randint(50, 750)
            
            particle = {
                'id': self.create_oval(x-1, y-1, x+1, y+1, 
                                     fill=colors.get("accent", "#888888"),
                                     outline="", tags="ambient_particle"),
                'x': x,
                'y': y,
                'dx': random.uniform(-0.5, 0.5),
                'dy': random.uniform(-0.5, 0.5),
                'life': random.randint(100, 300)
            }
            self.floating_particles.append(particle)

    def on_mouse_motion(self, event):
        """Handle mouse motion for interactive effects"""
        if not getattr(self.app, 'animation_enabled', False):
            return
            
        # Create subtle trail effect under cursor
        x, y = self.canvasx(event.x), self.canvasy(event.y)
        colors = self._get_theme_colors()
        
        if hasattr(self, '_last_cursor_particle'):
            self.delete(self._last_cursor_particle)
        
        # Create small particle at cursor position
        self._last_cursor_particle = self.create_oval(
            x-2, y-2, x+2, y+2,
            fill=colors.get("highlight", "#888888"),
            outline="", stipple="gray50"
        )
        
        # Auto-delete after short time
        self.after(200, lambda: self.delete(self._last_cursor_particle) if hasattr(self, '_last_cursor_particle') else None)

    def on_canvas_configure(self, event):
        """Handle canvas resize events"""
        # Recreate background effects when canvas is resized
        if self.background_grid_enabled:
            self.delete("bg_grid")
            self.create_background_grid()

    def animate_ambient_particles(self):
        """Animate ambient floating particles"""
        if not self.floating_particles or not getattr(self.app, 'animation_enabled', False):
            return
            
        particles_to_remove = []
        
        for particle in self.floating_particles:
            if isinstance(particle, dict) and 'id' in particle:
                # Update position
                particle['x'] += particle['dx']
                particle['y'] += particle['dy']
                particle['life'] -= 1
                
                # Bounce off edges
                if particle['x'] <= 0 or particle['x'] >= 1200:
                    particle['dx'] *= -1
                if particle['y'] <= 0 or particle['y'] >= 800:
                    particle['dy'] *= -1
                
                # Update visual position
                self.coords(particle['id'], 
                          particle['x']-1, particle['y']-1,
                          particle['x']+1, particle['y']+1)
                
                # Remove old particles
                if particle['life'] <= 0:
                    self.delete(particle['id'])
                    particles_to_remove.append(particle)
        
        # Remove dead particles
        for particle in particles_to_remove:
            self.floating_particles.remove(particle)
        
        # Add new particles occasionally
        if len(self.floating_particles) < 10 and random.random() < 0.1:
            self.create_ambient_particles()

    def _get_theme_effects(self):
        """Get theme effects from either new theme system or legacy system"""
        if hasattr(self.app, 'theme_manager') and self.app.current_theme in self.app.theme_manager.get_theme_names():
            return self.app.theme_manager.get_effects(self.app.current_theme)
        else:
            return {}
    def _get_theme_colors(self):
        """Get theme colors from either new theme system or legacy system"""
        if hasattr(self.app, 'theme_manager') and self.app.current_theme in self.app.theme_manager.get_theme_names():
            return self.app.theme_manager.get_colors(self.app.current_theme)
        else:
            return self.app.themes[self.app.current_theme]
        
    def start_animation(self):
        """Start the enhanced particle animation system"""
        if not self.animation_running:
            self.animation_running = True
            self.animate_particles()
            self.animate_ambient_particles()
    
    def stop_animation(self):
        """Stop the enhanced particle animation system"""
        self.animation_running = False
        if self.animation_job:
            self.after_cancel(self.animation_job)
            self.animation_job = None
        
        # Clear all particles and effects
        for item_id in self.particle_items.values():
            self.delete(item_id)
        self.particle_items.clear()
        self.particles.clear()
        
        # Clear ambient particles
        for particle in self.floating_particles:
            if isinstance(particle, dict) and 'id' in particle:
                self.delete(particle['id'])
        self.floating_particles.clear()
    
    def animate_particles(self):
        """Enhanced main animation loop for particles with trail effects"""
        if not self.animation_running:
            return
            
        # Update particle positions with advanced effects
        particles_to_remove = []
        for particle_id, particle in list(self.particles.items()):
            # Store previous position for trail effect
            prev_x, prev_y = particle.x, particle.y
            
            # Move particle along connection, adjusted by animation speed
            particle.progress += particle.speed * getattr(self.app, 'animation_speed', 1.0)
            
            # Get connection coordinates
            conn_coords = self.original_coords.get(particle.connection_id)
            if not conn_coords:
                particles_to_remove.append(particle_id)
                continue
                
            x1, y1, x2, y2 = conn_coords
            
            # Add slight curve to the particle path for more organic movement
            mid_x = (x1 + x2) / 2
            mid_y = (y1 + y2) / 2
            curve_offset = 10 * math.sin(particle.progress * math.pi)
            
            # Calculate curved position
            if abs(x2 - x1) > abs(y2 - y1):  # Horizontal connection
                particle.x = x1 + (x2 - x1) * particle.progress
                particle.y = y1 + (y2 - y1) * particle.progress + curve_offset
            else:  # Vertical connection
                particle.x = x1 + (x2 - x1) * particle.progress + curve_offset
                particle.y = y1 + (y2 - y1) * particle.progress
            
            # Create trail effect
            self.create_particle_trail(particle, prev_x, prev_y)
            
            # Draw particle with enhanced effects
            self.draw_enhanced_particle(particle)
            
            # Remove particles that have completed their journey
            if particle.progress >= 1.0:
                particles_to_remove.append(particle_id)
                # Create explosion effect at destination
                self.create_arrival_effect(particle.x, particle.y, particle.activity_type)
                
                # For guidance particles, create a new one to maintain continuous guidance
                if particle.particle_type == "guidance":
                    self.create_particle(particle.connection_id, particle.activity_type, "guidance")
        
        # Remove completed particles
        for particle_id in particles_to_remove:
            if particle_id in self.particle_items:
                self.delete(self.particle_items[particle_id])
                del self.particle_items[particle_id]
            if particle_id in self.particles:
                del self.particles[particle_id]
        
        # Update ambient particles
        self.animate_ambient_particles()
                
        # Schedule next animation frame with adaptive timing
        delay = int(30 / getattr(self.app, 'animation_speed', 1.0))
        delay = max(16, min(100, delay))  # 60fps to 10fps range
        self.animation_job = self.after(delay, self.animate_particles)

    def create_particle_trail(self, particle, prev_x, prev_y):
        """Create trailing effect behind moving particles"""
        if not hasattr(self, 'particle_trails'):
            self.particle_trails = {}
            
        trail_id = f"{particle.id}_trail"
        colors = self._get_theme_colors()
        
        # Create trail segment
        if prev_x != particle.x or prev_y != particle.y:
            trail_item = self.create_line(
                prev_x, prev_y, particle.x, particle.y,
                fill=colors.get("particle_trail", particle.color),
                width=2, stipple="gray50"
            )
            
            # Store trail and schedule removal
            if trail_id not in self.particle_trails:
                self.particle_trails[trail_id] = []
            self.particle_trails[trail_id].append(trail_item)
            
            # Remove old trail segments
            self.after(200, lambda item=trail_item: self.delete(item))

    def create_arrival_effect(self, x, y, activity_type):
        """Create visual effect when particle reaches destination"""
        colors = self._get_theme_colors()
        
        # Create expanding circle effect
        for i in range(3):
            circle = self.create_oval(
                x - 5 - i*3, y - 5 - i*3,
                x + 5 + i*3, y + 5 + i*3,
                outline=colors.get("accent", "#888888"),
                fill="", width=2-i
            )
            
            # Fade out effect
            self.after(100 * (i+1), lambda c=circle: self.delete(c))

    def draw_enhanced_particle(self, particle):
        """Draw a particle with enhanced visual effects"""
        # Remove existing particle item if it exists
        if particle.id in self.particle_items:
            self.delete(self.particle_items[particle.id])
            
        colors = self._get_theme_colors()
        effects = self._get_theme_effects()
        particle_color = particle.color if particle.color else colors["conn_color"]
        
        # Add glow effect if supported
        glow_intensity = effects.get("glow_intensity", 0)
        if glow_intensity > 0:
            # Create glow halo
            glow_size = particle.size + 4
            glow_item = self.create_oval(
                particle.x - glow_size/2, particle.y - glow_size/2,
                particle.x + glow_size/2, particle.y + glow_size/2,
                fill="", outline=particle_color, width=1, stipple="gray25"
            )
            # Schedule glow removal
            self.after(50, lambda: self.delete(glow_item))
        
        # Create main particle with enhanced appearance
        if particle.shape == "square":
            item_id = self.create_rectangle(
                particle.x - particle.size/2, particle.y - particle.size/2,
                particle.x + particle.size/2, particle.y + particle.size/2,
                fill=particle_color, outline="white", width=1
            )
        elif particle.shape == "diamond":
            item_id = self.create_polygon(
                particle.x, particle.y - particle.size/2,
                particle.x + particle.size/2, particle.y,
                particle.x, particle.y + particle.size/2,
                particle.x - particle.size/2, particle.y,
                fill=particle_color, outline="white", width=1
            )
        else:  # circle (default)
            item_id = self.create_oval(
                particle.x - particle.size/2, particle.y - particle.size/2,
                particle.x + particle.size/2, particle.y + particle.size/2,
                fill=particle_color, outline="white", width=1
            )
            
        self.particle_items[particle.id] = item_id
    
    def create_particle(self, connection_id: str, activity_type: str = "generic", particle_type: str = "data"):
        """Create a new particle for animation"""
        import uuid
        
        # Get connection coordinates
        conn_coords = self.original_coords.get(connection_id)
        if not conn_coords:
            return None
            
        x1, y1, x2, y2 = conn_coords
        
        # Determine particle properties based on activity type
        # Get colors from either new theme system or legacy system
        if hasattr(self.app, 'theme_manager') and self.app.current_theme in self.app.theme_manager.get_theme_names():
            theme_colors = self.app.theme_manager.get_colors(self.app.current_theme)
        else:
            theme_colors = self.app.themes[self.app.current_theme]
            
        if activity_type == "dns":
            color = "#4A90E2"  # Blue for DNS
            shape = "circle"
        elif activity_type == "http":
            color = "#F5A623"  # Yellow for HTTP
            shape = "square"
        elif activity_type == "file":
            color = "#D0021B"  # Red for file transfers
            shape = "diamond"
        else:
            color = theme_colors["conn_color"]  # Default connection color
            shape = "circle"
            
        # For guidance particles, use a different appearance
        if particle_type == "guidance":
            color = "#7ED321"  # Green for guidance
            shape = "circle"
            size = 6  # Larger for visibility
        else:
            size = 4 + random.random() * 4  # Random size between 4 and 8
            
        particle = Particle(
            id=str(uuid.uuid4()),
            x=x1,
            y=y1,
            connection_id=connection_id,
            progress=0.0,
            speed=0.02 + random.random() * 0.03,  # Random speed between 0.02 and 0.05
            color=color,
            size=size,
            shape=shape,
            activity_type=activity_type,
            particle_type=particle_type
        )
        
        self.particles[particle.id] = particle
        return particle
    
    def create_guidance_particles(self, context: str = "general"):
        """Create guidance particles to anticipate user's next steps"""
        if not self.app.adaptive_interface_enabled:
            return
            
        # Create subtle guidance particles on frequently used connections
        for conn_id in self.connections[:3]:  # Limit to first 3 connections
            # Create a guidance particle with slower speed for subtlety
            particle = Particle(
                id=str(uuid.uuid4()),
                x=0,  # Will be set based on connection
                y=0,  # Will be set based on connection
                connection_id=conn_id,
                progress=0.0,
                speed=0.01,  # Slow speed for subtlety
                color="#7ED321",  # Green for guidance
                size=6,
                shape="circle",
                activity_type="guidance",
                particle_type="guidance"
            )
            
            # Set initial position based on connection
            conn_coords = self.original_coords.get(conn_id)
            if conn_coords:
                x1, y1, x2, y2 = conn_coords
                particle.x = x1
                particle.y = y1
            
            self.particles[particle.id] = particle

    def show_context_menu(self, event):
        """Display a context menu on right-click."""
        context_menu = tk.Menu(self, tearoff=0)
        node = self.get_node_at_pos(event.x, event.y)

        if node and node.step.id in self.selected_node_ids:
            if len(self.selected_node_ids) > 1:
                context_menu.add_command(label="Delete Selected Steps", command=self.app.delete_selected_steps)
                context_menu.add_command(label="Toggle Enabled/Disabled", command=self.app.toggle_selected_steps_enabled)
            else:
                context_menu.add_command(label="Edit Step", command=lambda: self.app.edit_step(node.step.id))
                context_menu.add_command(label="Delete Step", command=self.app.delete_step)
                context_menu.add_separator()
                context_menu.add_command(label="Duplicate Step", command=lambda: self.app.duplicate_step(node.step.id))
                context_menu.add_command(label="Run from Here", command=lambda: self.app.run_from_step(node.step.id))
                context_menu.add_separator()
                context_menu.add_command(label="Toggle Enabled", command=lambda: self.toggle_step_enabled(node.step.id))
        else:
            context_menu.add_command(label="Add Step", command=self.app.add_step)

        try:
            context_menu.tk_popup(event.x_root, event.y_root)
        finally:
            context_menu.grab_release()
        self.bind("<Button-3>", self.show_context_menu)

    def toggle_step_enabled(self, step_id: str):
        """Toggle the enabled state of a step."""
        step = next((s for s in self.app.current_workflow.steps if s.id == step_id), None)
        if step:
            step.enabled = not step.enabled
            self.nodes[step_id].update_enabled_state()

    def get_node_at_pos(self, x: int, y: int) -> Optional[WorkflowCanvasNode]:
        """Find the node under the cursor."""
        items = self.find_overlapping(x, y, x, y)
        if not items:
            return None
        
        node_rect_id = None
        for item in reversed(items):
            if "node" in self.gettags(item):
                node_rect_id = item
                break
        
        if node_rect_id:
            for node in self.nodes.values():
                if node.rect_id == node_rect_id:
                    return node
        return None

    def start_connection(self, event):
        node = self.get_node_at_pos(event.x, event.y)
        if node:
            self.connection_start_node = node
            self.config(cursor="crosshair")

    def draw_connection_preview(self, event):
        if not self.connection_start_node:
            return
        
        if self.connection_preview_line:
            self.delete(self.connection_preview_line)
            self.connection_preview_line = None
            
        start_node = self.connection_start_node
        # Get colors from either new theme system or legacy system
        if hasattr(self.app, 'theme_manager') and self.app.current_theme in self.app.theme_manager.get_theme_names():
            colors = self.app.theme_manager.get_colors(self.app.current_theme)
        else:
            colors = self.app.themes[self.app.current_theme]
        
        self.connection_preview_line = self.create_line(
            start_node.step.pos_x + start_node.width / 2,
            start_node.step.pos_y + start_node.height / 2,
            event.x,
            event.y,
            fill=colors["conn_color"],
            dash=(4, 4),
            width=2
        )

    def end_connection(self, event):
        self.config(cursor="")
        
        if self.connection_preview_line:
            self.delete(self.connection_preview_line)
            self.connection_preview_line = None

        if not self.connection_start_node:
            return

        start_node = self.connection_start_node
        end_node = self.get_node_at_pos(event.x, event.y)
        self.connection_start_node = None

        if end_node and end_node != start_node:
            if self.is_circular_dependency(start_node.step, end_node.step):
                self.app.show_warning("Invalid Connection", "This connection would create a circular dependency.")
                return
            
            if start_node.step.id not in end_node.step.dependencies:
                end_node.step.dependencies.append(start_node.step.id)
                self.draw_all_connections()

    def is_circular_dependency(self, start_step: WorkflowStep, end_step: WorkflowStep) -> bool:
        """Check if making end_step dependent on start_step creates a cycle."""
        q = [end_step.id]
        visited = {end_step.id}
        
        while q:
            current_id = q.pop(0)
            if current_id == start_step.id:
                return True
                
            current_step = next((s for s in self.app.current_workflow.steps if s.id == current_id), None)
            if not current_step: continue
                
            for dep_id in current_step.dependencies:
                if dep_id not in visited:
                    visited.add(dep_id)
                    q.append(dep_id)
        return False

    def update_scroll_region(self):
        bbox = self.bbox("all")
        if bbox:
            self.config(scrollregion=bbox)
        else:
            self.config(scrollregion=(0, 0, self.winfo_width(), self.winfo_height()))

    def render_workflow(self, workflow: Workflow):
        self.delete("all")
        self.nodes = {}
        self.connections = []

        positions = {(s.pos_x, s.pos_y) for s in workflow.steps}
        has_layout_info = len(positions) > 1 or len(workflow.steps) <= 1
        
        for step in workflow.steps:
            self.nodes[step.id] = WorkflowCanvasNode(self, step)

        if not has_layout_info:
            self.auto_layout()
        
        # Initialize original coordinates for all nodes and connections
        self.update_all_original_coords()
        self.draw_all_connections()
        self.select_node(self.selected_node_id)
        self.update_scroll_region()

    def update_node_colors(self):
        """Update all node colors based on the current theme."""
        for node in self.nodes.values():
            # Update the node's fill color based on its status
            node.update_status(node.step.status if hasattr(node.step, 'status') else StepStatus.PENDING)
            # Update the node's outline based on its enabled state
            node.update_enabled_state()
            # Update the node's text color
            colors = node._get_theme_colors()
            self.itemconfig(node.text_id, fill=colors["node_text"])

    def auto_layout(self):
        """Arranges nodes in a simple grid layout if no position data is provided."""
        if not self.nodes:
            return

        x, y = 50, 50
        canvas_width = self.winfo_width() if self.winfo_width() > 1 else 1000
        node_width = 180
        spacing = 40

        for node in self.nodes.values():
            node.step.pos_x = x
            node.step.pos_y = y

            self.coords(node.rect_id, x, y, x + node.width, y + node.height)
            self.coords(node.text_id, x + node.width / 2, y + node.height / 2)

            x += node_width + spacing
            if x + node_width > canvas_width:
                x = 50
                y += node.height + spacing
        
        self.update_scroll_region()

    def draw_all_connections(self):
        """Draw all connections between nodes based on step dependencies."""
        # Clear existing connections
        for conn in self.connections:
            self.delete(conn)
        self.connections = []
        
        # Draw new connections
        for step in self.app.current_workflow.steps:
            if step.id not in self.nodes: 
                continue
            for dep_id in step.dependencies:
                if dep_id in self.nodes:
                    self.draw_connection(dep_id, step.id)

    def draw_connection(self, from_id: str, to_id: str):
        """Draw enhanced connection with visual effects"""
        from_node = self.nodes[from_id]
        to_node = self.nodes[to_id]
        colors = self._get_theme_colors()
        effects = self._get_theme_effects()
        
        # Calculate connection points with better positioning
        from_x = from_node.step.pos_x + from_node.width
        from_y = from_node.step.pos_y + from_node.height / 2
        to_x = to_node.step.pos_x
        to_y = to_node.step.pos_y + to_node.height / 2
        
        # Create curved connection for better visual appeal
        if abs(to_x - from_x) > 100:  # Long connection - use bezier curve
            mid_x = (from_x + to_x) / 2
            control_offset = min(abs(to_x - from_x) / 4, 50)
            
            # Create smooth curve using multiple line segments
            curve_points = []
            steps = 20
            for i in range(steps + 1):
                t = i / steps
                # Quadratic bezier curve
                x = (1-t)**2 * from_x + 2*(1-t)*t * (mid_x + control_offset) + t**2 * to_x
                y = (1-t)**2 * from_y + 2*(1-t)*t * from_y + t**2 * to_y
                curve_points.extend([x, y])
            
            line = self.create_line(
                curve_points, smooth=True, splinesteps=12,
                arrow=tk.LAST, fill=colors["conn_color"], width=3, 
                tags=(f"conn-from-{from_id}", f"conn-to-{to_id}", "connection")
            )
        else:
            # Straight line for short connections
            line = self.create_line(
                from_x, from_y, to_x, to_y,
                arrow=tk.LAST, fill=colors["conn_color"], width=3, 
                tags=(f"conn-from-{from_id}", f"conn-to-{to_id}", "connection")
            )
        
        # Add glow effect to connections if enabled
        if effects.get("glow_intensity", 0) > 0:
            glow_line = self.create_line(
                from_x, from_y, to_x, to_y,
                arrow=tk.LAST, fill=colors.get("glow_primary", colors["conn_color"]), 
                width=6, stipple="gray50",
                tags=(f"conn-glow-from-{from_id}", f"conn-glow-to-{to_id}", "connection_glow")
            )
            # Put glow behind main line
            self.tag_lower(glow_line)
        
        # Store original coordinates for animation system
        self.original_coords[line] = (from_x, from_y, to_x, to_y)
        self.connections.append(line)
        
        # Add connection pulse animation for special themes
        theme_name = getattr(self.app, 'current_theme', 'light')
        if theme_name in ['quantum_glow', 'neon_synthwave'] and getattr(self.app, 'animation_enabled', False):
            self.animate_connection(line, colors)
        
        return line

    def animate_connection(self, line_id, colors):
        """Animate connection with pulsing effect"""
        def pulse_connection(step=0):
            if line_id not in self.connections:
                return
                
            import math
            intensity = (math.sin(step * 0.2) + 1) / 2  # 0 to 1
            
            # Vary the connection color brightness
            base_color = colors["conn_color"]
            if base_color.startswith('#'):
                try:
                    # Convert hex to RGB, adjust brightness, convert back
                    r = int(base_color[1:3], 16)
                    g = int(base_color[3:5], 16)
                    b = int(base_color[5:7], 16)
                    
                    # Adjust brightness
                    r = min(255, int(r * (0.7 + 0.3 * intensity)))
                    g = min(255, int(g * (0.7 + 0.3 * intensity)))
                    b = min(255, int(b * (0.7 + 0.3 * intensity)))
                    
                    new_color = f"#{r:02x}{g:02x}{b:02x}"
                    self.itemconfig(line_id, fill=new_color)
                except:
                    pass
            
            # Continue animation
            if getattr(self.app, 'animation_enabled', False):
                self.after(100, lambda: pulse_connection(step + 1))

    def update_connections_for_node(self, step_id: str):
        # Remove connections involving this node
        self.delete(f"conn-from-{step_id}", f"conn-to-{step_id}")
        
        # Remove these connections from our connections list
        connections_to_remove = []
        for conn in self.connections:
            tags = self.gettags(conn)
            if f"conn-from-{step_id}" in tags or f"conn-to-{step_id}" in tags:
                connections_to_remove.append(conn)
        
        for conn in connections_to_remove:
            self.connections.remove(conn)
        
        # Redraw connections for this node
        for step in self.app.current_workflow.steps:
            if step_id in step.dependencies and step.id in self.nodes:
                # This step depends on the moved node
                self.draw_connection(step_id, step.id)
            elif step.id == step_id:
                # This is the moved node, redraw its outgoing connections
                for dep_id in step.dependencies:
                    if dep_id in self.nodes:
                        self.draw_connection(dep_id, step_id)

    def update_node_status(self, step_id: str, status: StepStatus):
        if step_id in self.nodes:
            self.nodes[step_id].update_status(status)

    def select_node(self, step_id: Optional[str], ctrl_pressed: bool = False):
        if not ctrl_pressed:
            # Clear previous selection
            for node_id in self.selected_node_ids:
                if node_id in self.nodes:
                    # Get colors from either new theme system or legacy system
                    if hasattr(self.app, 'theme_manager') and self.app.current_theme in self.app.theme_manager.get_theme_names():
                        colors = self.app.theme_manager.get_colors(self.app.current_theme)
                    else:
                        colors = self.app.themes[self.app.current_theme]
                    self.itemconfig(self.nodes[node_id].rect_id, outline=colors["node_outline"], width=2)
            self.selected_node_ids.clear()

        if step_id in self.selected_node_ids:
            self.selected_node_ids.remove(step_id)
            # Get colors from either new theme system or legacy system
            if hasattr(self.app, 'theme_manager') and self.app.current_theme in self.app.theme_manager.get_theme_names():
                colors = self.app.theme_manager.get_colors(self.app.current_theme)
            else:
                colors = self.app.themes[self.app.current_theme]
            self.itemconfig(self.nodes[step_id].rect_id, outline=colors["node_outline"], width=2)
        elif step_id:
            self.selected_node_ids.add(step_id)
            self.itemconfig(self.nodes[step_id].rect_id, outline="red", width=3)

        # For single selection compatibility
        if len(self.selected_node_ids) == 1:
            self.selected_node_id = list(self.selected_node_ids)[0]
            self.app.selected_step_id = self.selected_node_id
        else:
            self.selected_node_id = None
            self.app.selected_step_id = None