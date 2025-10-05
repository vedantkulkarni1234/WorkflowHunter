"""
File Manager for the Workflow Generator application.
Provides a GUI for browsing and managing scan output files with intelligent organization.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import os
import glob
import json
import shutil
from datetime import datetime
from pathlib import Path
import logging
import threading

# Import Gemini integration for intelligent file categorization
try:
    from gemini_integration import configure_api, generate_workflow_json
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    logging.warning("Gemini integration not available. File categorization will be limited.")

logger = logging.getLogger(__name__)


class FileManager(ttk.Frame):
    """File manager tab for browsing and managing scan output files."""
    
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        # Set the root directory to the project directory
        self.root_directory = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        # Create organized output directory
        self.output_directory = os.path.join(self.root_directory, "organized_outputs")
        self.ensure_output_directory()
        self.current_directory = self.output_directory
        self.create_widgets()
        self.refresh_file_list()
        # Start monitoring for new files
        self.monitor_new_files()
        
    def ensure_output_directory(self):
        """Ensure the organized output directory exists."""
        os.makedirs(self.output_directory, exist_ok=True)
        # Create subdirectories for organization
        subdirs = ["subdomain_recon", "port_scans", "vulnerability_scans", "http_analysis", "misc"]
        for subdir in subdirs:
            os.makedirs(os.path.join(self.output_directory, subdir), exist_ok=True)
        
    def create_widgets(self):
        """Create the file manager UI components."""
        # Configure styles
        self.style = ttk.Style()
        
        # Main toolbar
        toolbar = ttk.Frame(self)
        toolbar.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Button(toolbar, text="Refresh", command=self.refresh_file_list).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="Organize Files", command=self.organize_files).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="Open in Editor", command=self.open_in_editor).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="Delete", command=self.delete_selected).pack(side=tk.LEFT, padx=2)
        
        # Directory browser
        dir_frame = ttk.LabelFrame(self, text="Directory")
        dir_frame.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Label(dir_frame, text="Current Directory:").pack(side=tk.LEFT, padx=5)
        self.dir_var = tk.StringVar(value=self.current_directory)
        dir_entry = ttk.Entry(dir_frame, textvariable=self.dir_var, width=50)
        dir_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        dir_entry.bind('<Return>', self.change_directory)
        
        ttk.Button(dir_frame, text="Browse...", command=self.browse_directory).pack(side=tk.LEFT, padx=5)
        
        # File list
        list_frame = ttk.LabelFrame(self, text="Files")
        list_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Create Treeview with scrollbars
        tree_frame = ttk.Frame(list_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.tree = ttk.Treeview(tree_frame, columns=('name', 'size', 'modified', 'category'), show='headings')
        self.tree.heading('name', text='Name', command=lambda: self.sort_by_column('name', False))
        self.tree.heading('size', text='Size', command=lambda: self.sort_by_column('size', False))
        self.tree.heading('modified', text='Modified', command=lambda: self.sort_by_column('modified', False))
        self.tree.heading('category', text='Category', command=lambda: self.sort_by_column('category', False))
        
        self.tree.column('name', width=250)
        self.tree.column('size', width=100)
        self.tree.column('modified', width=150)
        self.tree.column('category', width=150)
        
        v_scroll = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        h_scroll = ttk.Scrollbar(tree_frame, orient=tk.HORIZONTAL, command=self.tree.xview)
        self.tree.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)
        
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        v_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        h_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.tree.bind('<Double-1>', self.on_file_double_click)
        
        # File preview
        preview_frame = ttk.LabelFrame(self, text="Preview")
        preview_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        self.preview_text = tk.Text(preview_frame, wrap=tk.WORD, state=tk.DISABLED)
        preview_scroll = ttk.Scrollbar(preview_frame, orient=tk.VERTICAL, command=self.preview_text.yview)
        self.preview_text.configure(yscrollcommand=preview_scroll.set)
        
        self.preview_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
        preview_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Status bar
        self.status_var = tk.StringVar()
        status_bar = ttk.Label(self, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        
    def monitor_new_files(self):
        """Monitor for new .txt files and organize them automatically."""
        def monitor():
            # Check for new .txt files in the project directory
            project_dir = self.root_directory
            txt_files = glob.glob(os.path.join(project_dir, "*.txt"))
            
            # Check if any new files need to be organized
            organized_files = []
            for txt_file in txt_files:
                filename = os.path.basename(txt_file)
                # Skip files already in organized_outputs
                if "organized_outputs" in txt_file:
                    continue
                    
                # Check if file has already been organized
                dest_path = os.path.join(self.output_directory, "misc", filename)
                if not os.path.exists(dest_path):
                    # Move file to organized directory
                    try:
                        shutil.move(txt_file, dest_path)
                        organized_files.append(filename)
                    except Exception as e:
                        logger.error(f"Error moving file {filename}: {e}")
            
            if organized_files:
                # Update UI on main thread
                self.after(0, lambda: self.refresh_file_list())
                self.after(0, lambda: self.status_var.set(f"Organized {len(organized_files)} new files"))
                
            # Schedule next check
            self.after(5000, monitor)  # Check every 5 seconds
            
        # Start monitoring
        self.after(5000, monitor)
        
    def organize_files(self):
        """Organize files using intelligent categorization."""
        # Run organization in a separate thread to prevent UI freezing
        threading.Thread(target=self._organize_files_thread, daemon=True).start()
        
    def _organize_files_thread(self):
        """Thread function to organize files."""
        try:
            self.after(0, lambda: self.status_var.set("Organizing files..."))
            
            # Get all .txt files in project directory
            project_dir = self.root_directory
            txt_files = glob.glob(os.path.join(project_dir, "*.txt"))
            
            organized_count = 0
            for txt_file in txt_files:
                filename = os.path.basename(txt_file)
                # Skip files already in organized_outputs
                if "organized_outputs" in txt_file:
                    continue
                    
                # Determine category using intelligent methods
                category = self.categorize_file(txt_file)
                
                # Create category directory if it doesn't exist
                category_dir = os.path.join(self.output_directory, category)
                os.makedirs(category_dir, exist_ok=True)
                
                # Move file to appropriate directory
                dest_path = os.path.join(category_dir, filename)
                if not os.path.exists(dest_path):
                    shutil.move(txt_file, dest_path)
                    organized_count += 1
                    
            # Update UI
            self.after(0, lambda: self.refresh_file_list())
            self.after(0, lambda: self.status_var.set(f"Organized {organized_count} files"))
            
        except Exception as e:
            logger.error(f"Error organizing files: {e}")
            self.after(0, lambda: messagebox.showerror("Error", f"Failed to organize files: {e}", parent=self))
            
    def categorize_file(self, file_path):
        """Categorize a file based on its content using intelligent methods."""
        filename = os.path.basename(file_path)
        
        # First, try to categorize based on filename patterns
        if any(keyword in filename.lower() for keyword in ["subfinder", "subdomain", "assetfinder", "amass"]):
            return "subdomain_recon"
        elif any(keyword in filename.lower() for keyword in ["nmap", "port", "scan"]):
            return "port_scans"
        elif any(keyword in filename.lower() for keyword in ["vuln", "nikto", "nessus", "openvas"]):
            return "vulnerability_scans"
        elif any(keyword in filename.lower() for keyword in ["http", "https", "web", "aquatone", "screenshot"]):
            return "http_analysis"
            
        # If Gemini is available, try to categorize based on content
        if GEMINI_AVAILABLE and hasattr(self.app, 'settings') and self.app.settings.get("gemini_api_key"):
            try:
                # Read first few lines of the file for categorization
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read(1000)  # Read first 1000 characters
                    
                # Use Gemini to categorize the content
                api_key = self.app.settings.get("gemini_api_key")
                prompt = f"Based on the following content, categorize this file into one of these categories: subdomain_recon, port_scans, vulnerability_scans, http_analysis, or misc. Respond with only the category name.\n\nContent:\n{content}"
                
                # Configure API
                configure_api(api_key)
                
                # Import the model
                import google.generativeai as genai
                model = genai.GenerativeModel('gemini-2.5-flash')
                
                # Generate response
                response = model.generate_content(prompt)
                if response.text:
                    category = response.text.strip().lower()
                    # Validate category
                    valid_categories = ["subdomain_recon", "port_scans", "vulnerability_scans", "http_analysis", "misc"]
                    if category in valid_categories:
                        return category
            except Exception as e:
                logger.warning(f"Failed to categorize file with Gemini: {e}")
                
        # Default to misc if no other category fits
        return "misc"
        
    def refresh_file_list(self):
        """Refresh the file list in the current directory."""
        try:
            # Clear existing items
            for item in self.tree.get_children():
                self.tree.delete(item)
                
            # Get files in current directory and subdirectories
            files = []
            for root, dirs, filenames in os.walk(self.current_directory):
                for filename in filenames:
                    if filename.endswith('.txt'):
                        file_path = os.path.join(root, filename)
                        stat = os.stat(file_path)
                        # Get relative path for display
                        rel_path = os.path.relpath(file_path, self.current_directory)
                        # Get category from subdirectory
                        category = os.path.basename(os.path.dirname(file_path)) if os.path.dirname(file_path) != self.current_directory else "root"
                        
                        files.append({
                            'name': rel_path,
                            'path': file_path,
                            'is_dir': False,
                            'size': stat.st_size,
                            'modified': stat.st_mtime,
                            'category': category
                        })
            
            # Sort by name by default
            files.sort(key=lambda x: x['name'].lower())
            
            # Add files to treeview
            for file_info in files:
                size_str = self.format_file_size(file_info['size'])
                modified_str = datetime.fromtimestamp(file_info['modified']).strftime('%Y-%m-%d %H:%M:%S')
                
                self.tree.insert('', tk.END, values=(
                    file_info['name'],
                    size_str,
                    modified_str,
                    file_info['category']
                ), tags=(file_info['path'],))
                
            self.status_var.set(f"Showing {len(files)} files in {self.current_directory}")
            self.dir_var.set(self.current_directory)
            
        except Exception as e:
            logger.error(f"Error refreshing file list: {e}")
            messagebox.showerror("Error", f"Failed to refresh file list: {e}", parent=self)
            
    def format_file_size(self, size_bytes):
        """Format file size in human readable format."""
        if size_bytes == 0:
            return "0 B"
        size_names = ["B", "KB", "MB", "GB"]
        i = 0
        while size_bytes >= 1024 and i < len(size_names) - 1:
            size_bytes /= 1024.0
            i += 1
        return f"{size_bytes:.1f} {size_names[i]}"
        
    def sort_by_column(self, col, reverse):
        """Sort the treeview by a column."""
        # Get all items and sort them
        items = [(self.tree.set(k, col), k) for k in self.tree.get_children('')]
        
        # Special sorting for size column
        if col == 'size':
            # Convert size strings to numbers for proper sorting
            def size_key(item):
                size_str = item[0]
                if not size_str:
                    return 0
                units = {'B': 0, 'KB': 1, 'MB': 2, 'GB': 3}
                try:
                    value, unit = size_str.split(' ')
                    return float(value) * (1024 ** units[unit])
                except:
                    return 0
            items.sort(key=size_key, reverse=reverse)
        else:
            # Normal string sorting for other columns
            items.sort(reverse=reverse)
            
        # Rearrange items in sorted positions
        for index, (val, k) in enumerate(items):
            self.tree.move(k, '', index)
            
        # Reverse sort next time
        self.tree.heading(col, command=lambda: self.sort_by_column(col, not reverse))
        
    def on_file_double_click(self, event):
        """Handle double-click on a file."""
        selection = self.tree.selection()
        if selection:
            item = selection[0]
            file_path = self.tree.item(item, 'tags')[0]
            self.preview_file(file_path)
            
    def preview_file(self, file_path):
        """Preview the content of a text file."""
        try:
            self.preview_text.config(state=tk.NORMAL)
            self.preview_text.delete(1.0, tk.END)
            
            # Read and display file content
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read(10000)  # Limit to first 10KB for performance
                if len(content) == 10000:
                    content += "\n\n... (file truncated for preview) ..."
                self.preview_text.insert(tk.END, content)
                
            self.preview_text.config(state=tk.DISABLED)
            self.status_var.set(f"Previewing: {os.path.basename(file_path)}")
            
        except Exception as e:
            logger.error(f"Error previewing file: {e}")
            self.preview_text.config(state=tk.NORMAL)
            self.preview_text.delete(1.0, tk.END)
            self.preview_text.insert(tk.END, f"Error previewing file: {e}")
            self.preview_text.config(state=tk.DISABLED)
            
    def change_directory(self, event=None):
        """Change to a new directory."""
        new_dir = self.dir_var.get()
        if os.path.isdir(new_dir):
            self.current_directory = new_dir
            self.refresh_file_list()
        else:
            messagebox.showerror("Invalid Directory", f"'{new_dir}' is not a valid directory.", parent=self)
            
    def browse_directory(self):
        """Open a directory browser dialog."""
        directory = filedialog.askdirectory(
            initialdir=self.current_directory,
            title="Select Directory",
            parent=self
        )
        if directory:
            self.current_directory = directory
            self.refresh_file_list()
            
    def open_in_editor(self):
        """Open selected file in external editor."""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a file to open.", parent=self)
            return
            
        item = selection[0]
        file_path = self.tree.item(item, 'tags')[0]
        
        try:
            # Try to open with default editor
            import subprocess
            import platform
            
            system = platform.system()
            if system == "Windows":
                os.startfile(file_path)
            elif system == "Darwin":  # macOS
                subprocess.call(["open", file_path])
            else:  # Linux and others
                subprocess.call(["xdg-open", file_path])
                
            self.status_var.set(f"Opened {os.path.basename(file_path)} in external editor")
        except Exception as e:
            logger.error(f"Error opening file in editor: {e}")
            messagebox.showerror("Error", f"Failed to open file in editor: {e}", parent=self)
            
    def delete_selected(self):
        """Delete selected file."""
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a file to delete.", parent=self)
            return
            
        item = selection[0]
        file_path = self.tree.item(item, 'tags')[0]
        file_name = os.path.basename(file_path)
        
        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete '{file_name}'?", parent=self):
            try:
                os.remove(file_path)
                self.refresh_file_list()
                self.status_var.set(f"Deleted {file_name}")
            except Exception as e:
                logger.error(f"Error deleting file: {e}")
                messagebox.showerror("Error", f"Failed to delete file: {e}", parent=self)