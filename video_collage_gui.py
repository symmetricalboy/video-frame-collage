#!/usr/bin/env python3
"""
Video Frame Collage - GUI Application

A user-friendly Windows application for creating video frame collages.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import os
from pathlib import Path
import sys
import webbrowser

try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

# Import our core functionality
from video_frame_collage import VideoFrameCollage


class VideoCollageGUI:
    def __init__(self, root):
        print("DEBUG: Initializing VideoCollageGUI class...")
        self.root = root
        self.root.title("Video Frame Collage Creator")
        self.root.geometry("600x700")
        self.root.resizable(True, False)
        print("DEBUG: Root window configured.")
        
        # Set window icon
        self.set_window_icon()
        print("DEBUG: Window icon set.")
        
        # Variables
        self.input_type = tk.StringVar(value="youtube")
        self.youtube_url = tk.StringVar()
        self.local_file_path = tk.StringVar()
        self.output_directory = tk.StringVar(value=str(Path.home() / "Downloads"))
        self.output_filename = tk.StringVar()
        self.is_processing = False
        print("DEBUG: Variables initialized.")
        
        self.setup_ui()
        print("DEBUG: setup_ui() called.")
        
    def set_window_icon(self):
        """Set the window icon with proper PyInstaller support."""
        import sys
        
        try:
            icon_filename = "video-frame-collage.ico"
            # When running as PyInstaller exe, files are in different locations
            if getattr(sys, 'frozen', False):
                # Running as PyInstaller exe - files are in sys._MEIPASS
                base_path = sys._MEIPASS
                icon_path = os.path.join(base_path, icon_filename)
            else:
                # Running from source
                icon_path = icon_filename
            
            if os.path.exists(icon_path):
                self.root.iconbitmap(icon_path)
                print(f"DEBUG: Successfully set icon from {icon_path}")
            else:
                print(f"DEBUG: Icon file not found at {icon_path}")
                
        except Exception as e:
            print(f"CRITICAL ERROR setting window icon: {e}")
            pass
        
    def setup_ui(self):
        """Create the user interface."""
        
        # Main container with padding
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        
        row = 0
        
        # Title and description
        title_label = ttk.Label(main_frame, text="Video Frame Collage Creator", 
                               font=("Segoe UI", 16, "bold"))
        title_label.grid(row=row, column=0, pady=(0, 10))
        row += 1
        
        description = (
            "Create beautiful frame collages from videos! This tool extracts frames at 1fps,\n"
            "automatically crops borders, and arranges them in a tight square grid.\n\n"
            "✓ Works with YouTube URLs and local video files\n"
            "✓ Automatically detects and removes letter/pillarboxing\n"
            "✓ Creates ~10240x10240px high-quality collages\n"
            "✓ Perfect for showcasing video content progression"
        )
        desc_label = ttk.Label(main_frame, text=description, font=("Segoe UI", 10))
        desc_label.grid(row=row, column=0, pady=(0, 20))
        row += 1
        
        # Separator
        ttk.Separator(main_frame, orient='horizontal').grid(row=row, column=0, sticky=(tk.W, tk.E), pady=(0, 20))
        row += 1
        
        # Input type selection
        input_frame = ttk.LabelFrame(main_frame, text="Video Source", padding="15")
        input_frame.grid(row=row, column=0, sticky=(tk.W, tk.E), pady=(0, 15))
        input_frame.columnconfigure(1, weight=1)
        row += 1
        
        # YouTube URL option
        youtube_radio = ttk.Radiobutton(input_frame, text="YouTube URL", 
                                       variable=self.input_type, value="youtube",
                                       command=self.on_input_type_change)
        youtube_radio.grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        
        self.youtube_entry = ttk.Entry(input_frame, textvariable=self.youtube_url, 
                                      font=("Segoe UI", 10))
        self.youtube_entry.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 0), pady=(0, 5))
        
        # Local file option
        file_radio = ttk.Radiobutton(input_frame, text="Local Video File", 
                                    variable=self.input_type, value="file",
                                    command=self.on_input_type_change)
        file_radio.grid(row=1, column=0, sticky=tk.W)
        
        file_frame = ttk.Frame(input_frame)
        file_frame.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(10, 0))
        file_frame.columnconfigure(0, weight=1)
        
        self.file_entry = ttk.Entry(file_frame, textvariable=self.local_file_path, 
                                   font=("Segoe UI", 10), state="disabled")
        self.file_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 10))
        
        self.browse_button = ttk.Button(file_frame, text="Browse...", 
                                       command=self.browse_file, state="disabled")
        self.browse_button.grid(row=0, column=1)
        
        # Output settings
        output_frame = ttk.LabelFrame(main_frame, text="Output Settings", padding="15")
        output_frame.grid(row=row, column=0, sticky=(tk.W, tk.E), pady=(0, 15))
        output_frame.columnconfigure(1, weight=1)
        row += 1
        
        # Output directory
        ttk.Label(output_frame, text="Output Directory:").grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        
        dir_frame = ttk.Frame(output_frame)
        dir_frame.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 0), pady=(0, 5))
        dir_frame.columnconfigure(0, weight=1)
        
        self.dir_entry = ttk.Entry(dir_frame, textvariable=self.output_directory, 
                                  font=("Segoe UI", 10))
        self.dir_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 10))
        
        ttk.Button(dir_frame, text="Browse...", 
                  command=self.browse_output_dir).grid(row=0, column=1)
        
        # Output filename (optional)
        ttk.Label(output_frame, text="Filename (optional):").grid(row=1, column=0, sticky=tk.W)
        
        filename_frame = ttk.Frame(output_frame)
        filename_frame.grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(10, 0))
        filename_frame.columnconfigure(0, weight=1)
        
        self.filename_entry = ttk.Entry(filename_frame, textvariable=self.output_filename, 
                                       font=("Segoe UI", 10))
        self.filename_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 10))
        
        ttk.Label(filename_frame, text=".png").grid(row=0, column=1)
        
        # Progress section
        progress_frame = ttk.LabelFrame(main_frame, text="Progress", padding="15")
        progress_frame.grid(row=row, column=0, sticky=(tk.W, tk.E), pady=(0, 15))
        progress_frame.columnconfigure(0, weight=1)
        row += 1
        
        self.progress_bar = ttk.Progressbar(progress_frame, mode='indeterminate', value=0)
        self.progress_bar.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        self.status_label = ttk.Label(progress_frame, text="Ready to create collage", 
                                     font=("Segoe UI", 10))
        self.status_label.grid(row=1, column=0)
        
        # Action buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=row, column=0, pady=(0, 10))
        row += 1
        
        self.create_button = ttk.Button(button_frame, text="Create Collage", 
                                       command=self.create_collage, 
                                       style="Accent.TButton")
        self.create_button.grid(row=0, column=0, padx=(0, 10))
        
        ttk.Button(button_frame, text="Exit", 
                  command=self.root.quit).grid(row=0, column=1)
        
        # GitHub link
        row += 1
        github_link = ttk.Label(main_frame, text="https://github.com/symmetricalboy/video-frame-collage", 
                               foreground="blue", cursor="hand2", font=("Segoe UI", 9, "underline"))
        github_link.grid(row=row, column=0, pady=(15, 0))
        github_link.bind("<Button-1>", lambda e: self.open_link("https://github.com/symmetricalboy/video-frame-collage"))
        
        # Initial state
        self.on_input_type_change()
    
    def open_link(self, url):
        """Open a URL in the default web browser."""
        webbrowser.open_new(url)
        
    def on_input_type_change(self):
        """Handle input type radio button changes."""
        if self.input_type.get() == "youtube":
            self.youtube_entry.config(state="normal")
            self.file_entry.config(state="disabled")
            self.browse_button.config(state="disabled")
        else:
            self.youtube_entry.config(state="disabled")
            self.file_entry.config(state="normal")
            self.browse_button.config(state="normal")
    
    def browse_file(self):
        """Open file dialog to select video file."""
        filetypes = [
            ("Video files", "*.mp4 *.avi *.mov *.mkv *.wmv *.flv *.webm *.m4v"),
            ("All files", "*.*")
        ]
        filename = filedialog.askopenfilename(
            title="Select Video File",
            filetypes=filetypes
        )
        if filename:
            self.local_file_path.set(filename)
    
    def browse_output_dir(self):
        """Open dialog to select output directory."""
        directory = filedialog.askdirectory(
            title="Select Output Directory",
            initialdir=self.output_directory.get()
        )
        if directory:
            self.output_directory.set(directory)
    
    def validate_inputs(self):
        """Validate user inputs."""
        if self.input_type.get() == "youtube":
            url = self.youtube_url.get().strip()
            if not url:
                messagebox.showerror("Error", "Please enter a YouTube URL")
                return False
            if "youtube.com" not in url and "youtu.be" not in url:
                messagebox.showwarning("Warning", "This doesn't look like a YouTube URL. Continue anyway?")
        else:
            file_path = self.local_file_path.get().strip()
            if not file_path:
                messagebox.showerror("Error", "Please select a video file")
                return False
            if not os.path.exists(file_path):
                messagebox.showerror("Error", "Selected video file doesn't exist")
                return False
        
        output_dir = self.output_directory.get().strip()
        if not output_dir:
            messagebox.showerror("Error", "Please select an output directory")
            return False
        if not os.path.exists(output_dir):
            messagebox.showerror("Error", "Output directory doesn't exist")
            return False
            
        return True
    
    def update_status(self, message):
        """Update status label."""
        self.status_label.config(text=message)
        self.root.update_idletasks()
    
    def create_collage(self):
        """Create the video collage in a separate thread."""
        if self.is_processing:
            return
            
        if not self.validate_inputs():
            return
        
        # Start processing in background thread
        self.is_processing = True
        self.create_button.config(state="disabled")
        self.progress_bar.start(10)
        
        thread = threading.Thread(target=self.process_video, daemon=True)
        thread.start()
    
    def process_video(self):
        """Process the video (runs in background thread)."""
        try:
            # Determine input source
            if self.input_type.get() == "youtube":
                input_source = self.youtube_url.get().strip()
            else:
                input_source = self.local_file_path.get().strip()
            
            # Determine output path
            output_dir = self.output_directory.get().strip()
            filename = self.output_filename.get().strip()
            
            if filename:
                if not filename.endswith('.png'):
                    filename += '.png'
                output_path = os.path.join(output_dir, filename)
            else:
                output_path = None  # Let the tool decide
            
            # Update status
            self.root.after(0, self.update_status, "Initializing...")
            
            # Create progress callback for real-time updates
            def progress_callback(message):
                self.root.after(0, self.update_status, message)
            
            # Create collage
            with VideoFrameCollage(input_source, output_path, progress_callback) as collage_maker:
                collage_maker.create_collage_from_video()
                
                # Success
                final_path = collage_maker.output_image
                self.root.after(0, self.on_success, str(final_path))
                
        except Exception as e:
            self.root.after(0, self.on_error, str(e))
    
    def on_success(self, output_path):
        """Handle successful completion."""
        self.progress_bar.stop()
        self.create_button.config(state="normal")
        self.is_processing = False
        
        self.update_status(f"Collage created successfully!")
        
        # Show success dialog with option to open file/folder
        result = messagebox.askyesno(
            "Success!", 
            f"Collage created successfully!\n\nSaved to: {output_path}\n\nWould you like to open the output folder?",
            icon="question"
        )
        
        if result:
            # Open the folder containing the output file
            output_dir = os.path.dirname(output_path)
            os.startfile(output_dir)
    
    def on_error(self, error_message):
        """Handle processing errors."""
        self.progress_bar.stop()
        self.create_button.config(state="normal")
        self.is_processing = False
        
        self.update_status("Error occurred")
        messagebox.showerror("Error", f"An error occurred:\n\n{error_message}")


def main():
    """Main entry point for the GUI application."""
    root = tk.Tk()
    
    # Set icon if available
    try:
        # You can add an icon file here
        # root.iconbitmap("icon.ico")
        pass
    except:
        pass
    
    # Create and run the application
    app = VideoCollageGUI(root)
    
    # Center the window
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f"{width}x{height}+{x}+{y}")
    
    root.mainloop()


if __name__ == '__main__':
    main()
