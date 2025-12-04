"""
Color Magic - Interactive Coloring Book Application
=====================================================
A professional, responsive coloring book application with modern UI design.

Features:
- Advanced preprocessing for better region detection
- Outline preservation to maintain crisp edges
- Interactive color palette with 30+ colors
- Undo/Redo functionality
- Fully responsive UI that adapts to all screen sizes
- Modern, sleek design
- Fullscreen support
- Automatic timestamped saves

Authors: Ain e Muhammad, Shreya Amagowni, Vaishnavi Bachhav, Leeshma Adari
Date: November 2025

Enhanced with preprocessing logic from color_fill.py for superior coloring results.
"""

import cv2
import numpy as np
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from functools import partial
from PIL import Image, ImageTk
import os
from datetime import datetime

DRAWINGS_FOLDER = "./images"

# ----------------- Screen Detection & Responsive Scaling -----------------
def get_screen_info():
    """
    Get screen dimensions and calculate scaling factors for responsive UI.
    Returns a dictionary with screen info and scaling factors.
    """
    # Create a temporary root to get screen info
    temp_root = tk.Tk()
    temp_root.withdraw()  # Hide the window
    
    screen_width = temp_root.winfo_screenwidth()
    screen_height = temp_root.winfo_screenheight()
    
    # Try to get DPI (may not work on all systems)
    try:
        dpi = temp_root.winfo_fpixels('1i')  # DPI scaling
    except:
        dpi = 96  # Default DPI if detection fails
    
    temp_root.destroy()
    
    # Calculate base scaling factor (normalized to 1920x1080 as reference)
    ref_width, ref_height = 1920, 1080
    width_scale = screen_width / ref_width
    height_scale = screen_height / ref_height
    scale_factor = min(width_scale, height_scale)  # Use minimum to ensure everything fits
    
    # Clamp scale factor to reasonable bounds
    scale_factor = max(0.6, min(2.0, scale_factor))
    
    # Calculate base unit size (for consistent spacing)
    base_unit = min(screen_width, screen_height) / 40
    
    return {
        'width': screen_width,
        'height': screen_height,
        'dpi': dpi,
        'scale': scale_factor,
        'base_unit': base_unit,
        'width_scale': width_scale,
        'height_scale': height_scale
    }

def get_responsive_font_size(base_size, screen_info):
    """Calculate responsive font size based on screen scaling."""
    return max(8, int(base_size * screen_info['scale']))

def get_responsive_size(base_size, screen_info, min_size=None, max_size=None):
    """Calculate responsive size with optional min/max constraints."""
    size = int(base_size * screen_info['scale'])
    if min_size is not None:
        size = max(min_size, size)
    if max_size is not None:
        size = min(max_size, size)
    return size


def create_outline_mask(image, low_threshold=60, high_threshold=150, dilation_iterations=1):
    """
    Create a high-fidelity outline mask using Canny edges so only true outlines are preserved.
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    edges = cv2.Canny(blurred, low_threshold, high_threshold)
    
    if dilation_iterations > 0:
        kernel = np.ones((3, 3), np.uint8)
        edges = cv2.dilate(edges, kernel, iterations=dilation_iterations)
    
    return edges

# ----------------- Image Preprocessing (from color_fill.py) -----------------
def preprocess_image(image):
    """
    Preprocess the coloring book image to create clean outlines.
    This helps prevent color bleeding between regions.
    """
    # Convert to grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # Apply thresholding to get binary black-and-white image
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    
    # Invert so that lines are white and regions are black
    binary_inv = cv2.bitwise_not(binary)
    
    # Perform morphological closing to close gaps in the lines
    kernel = np.ones((3, 3), np.uint8)
    closed = cv2.morphologyEx(binary_inv, cv2.MORPH_CLOSE, kernel, iterations=2)
    
    # Dilate the outlines slightly to strengthen boundaries
    dilated = cv2.dilate(closed, kernel, iterations=1)
    
    # Invert back so regions are white and lines are black
    final_binary = cv2.bitwise_not(dilated)
    
    # Create outline mask directly from the original drawing to preserve smooth lines
    outline_mask = create_outline_mask(image)
    
    return final_binary, outline_mask

def preserve_outlines(colored_image, outline_mask, outline_source):
    """
    Restore the original outlines on top of the colored image using the high fidelity source.
    """
    # Ensure outline_mask matches the colored image dimensions
    if outline_mask.shape[:2] != colored_image.shape[:2]:
        h, w = colored_image.shape[:2]
        outline_mask = cv2.resize(outline_mask, (w, h), interpolation=cv2.INTER_NEAREST)
    
    # Convert any 3-channel mask to single channel
    if len(outline_mask.shape) == 3:
        outline_mask = cv2.cvtColor(outline_mask, cv2.COLOR_BGR2GRAY)
    
    # Guarantee binary mask (0 background, 255 outlines)
    _, outline_mask = cv2.threshold(outline_mask, 127, 255, cv2.THRESH_BINARY)
    
    # Ensure outline source matches dimensions
    if outline_source.shape[:2] != colored_image.shape[:2]:
        h, w = colored_image.shape[:2]
        outline_source = cv2.resize(outline_source, (w, h), interpolation=cv2.INTER_LINEAR)
    
    if not colored_image.flags['C_CONTIGUOUS']:
        colored_image = np.ascontiguousarray(colored_image)
    if not outline_source.flags['C_CONTIGUOUS']:
        outline_source = np.ascontiguousarray(outline_source)
    
    final_image = colored_image.copy()
    outline_pixels = outline_mask == 255
    final_image[outline_pixels] = outline_source[outline_pixels]
    
    if not final_image.flags['C_CONTIGUOUS']:
        final_image = np.ascontiguousarray(final_image)
    
    return final_image

# ----------------- Landing Page -----------------
def get_drawings():
    drawings = [os.path.join(DRAWINGS_FOLDER,f) for f in os.listdir(DRAWINGS_FOLDER) if f.lower().endswith(('.png','.jpg','.jpeg'))]
    drawings.sort()
    return drawings

def launch_landing_page():
    # Get screen info for responsive design
    screen_info = get_screen_info()
    
    root = tk.Tk()
    root.title("Color Magic - Interactive Coloring Book")
    
    # Start in fullscreen
    root.attributes('-fullscreen', True)
    root.configure(bg="#f8f9fa")
    
    # Bind F11 to toggle fullscreen and Esc to exit fullscreen
    def toggle_fullscreen(event=None):
        root.attributes('-fullscreen', not root.attributes('-fullscreen'))
    
    def exit_fullscreen(event=None):
        root.attributes('-fullscreen', False)
    
    root.bind('<F11>', toggle_fullscreen)
    root.bind('<Escape>', exit_fullscreen)
    
    # Responsive header height and fonts
    header_height = get_responsive_size(120, screen_info, min_size=80, max_size=150)
    header_title_font = get_responsive_font_size(36, screen_info)
    header_subtitle_font = get_responsive_font_size(12, screen_info)
    header_padding = get_responsive_size(20, screen_info, min_size=15, max_size=30)
    
    # Header with modern gradient effect
    header_frame = tk.Frame(root, bg="#6c5ce7", height=header_height)
    header_frame.pack(fill=tk.X)
    header_frame.pack_propagate(False)
    
    tk.Label(header_frame, text="🎨 Color Magic", 
             font=("Helvetica", header_title_font, "bold"), bg="#6c5ce7", fg="white").pack(pady=header_padding)
    tk.Label(header_frame, text="Interactive Coloring Book Application", 
             font=("Helvetica", header_subtitle_font), bg="#6c5ce7", fg="#dfe6e9").pack()
    
    # Responsive info banner
    info_height = get_responsive_size(60, screen_info, min_size=50, max_size=80)
    info_font = get_responsive_font_size(13, screen_info)
    info_padding = get_responsive_size(18, screen_info, min_size=12, max_size=25)
    
    # Info banner with instructions
    info_frame = tk.Frame(root, bg="#74b9ff", height=info_height)
    info_frame.pack(fill=tk.X)
    info_frame.pack_propagate(False)
    
    tk.Label(info_frame, text="💡 Choose your favorite drawing below and bring it to life with colors!", 
             font=("Helvetica", info_font, "italic"), bg="#74b9ff", fg="white").pack(pady=info_padding)
    
    # Responsive thumbnail size
    thumbnail_size = get_responsive_size(200, screen_info, min_size=150, max_size=280)

    # Responsive spacing
    card_padding = get_responsive_size(25, screen_info, min_size=15, max_size=35)
    card_inner_padding = get_responsive_size(15, screen_info, min_size=10, max_size=20)
    canvas_padding = get_responsive_size(20, screen_info, min_size=10, max_size=30)


    # Responsive grid columns based on window width
    # Calculate how many columns fit dynamically
    available_width = screen_info['width'] - 40  # leave small margin
    grid_columns = max(1, available_width // (thumbnail_size + card_padding*2))
    grid_columns = min(grid_columns, 6)  # optional maximum columns
    
    
    # Responsive fonts
    card_name_font = get_responsive_font_size(12, screen_info)
    card_hint_font = get_responsive_font_size(9, screen_info)
    no_drawings_font = get_responsive_font_size(14, screen_info)
    footer_font = get_responsive_font_size(10, screen_info)
    
    # Scrollable frame for drawings
    canvas = tk.Canvas(root, bg="#f8f9fa", highlightthickness=0)
    scrollbar = ttk.Scrollbar(root, orient="vertical", command=canvas.yview)
    scrollable_frame = tk.Frame(canvas, bg="#f8f9fa")
    
    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )
    
    canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)
    
    drawings = get_drawings()
    if not drawings:
        # No drawings found message
        no_drawings_padding = get_responsive_size(100, screen_info, min_size=50, max_size=150)
        tk.Label(scrollable_frame, 
                text="No drawings found in the images folder.\nPlease add some images to get started!",
                font=("Helvetica", no_drawings_font), bg="#f8f9fa", fg="#636e72", justify=tk.CENTER).pack(pady=no_drawings_padding)
    
    for i, img_path in enumerate(drawings):
        # Create modern card frame for each drawing
        card_container = tk.Frame(scrollable_frame, bg="#f8f9fa")
        card_container.grid(row=i//grid_columns, column=i%grid_columns, padx=card_padding, pady=card_padding)
        
        card = tk.Frame(card_container, bg="white", relief=tk.FLAT, bd=0, 
                       highlightbackground="#b2bec3", highlightthickness=1)
        card.pack(padx=5, pady=5)
        
        # Add hover effect simulation with a shadow frame
        shadow = tk.Frame(card_container, bg="#dfe6e9")
        shadow.place(x=8, y=8, relwidth=1, relheight=1)
        card.lift()
        
        thumb = cv2.imread(img_path)
        if thumb is None:
            print(f"[Color Magic] Skipping '{img_path}' - unable to load image.")
            continue
        thumb = cv2.resize(thumb, (thumbnail_size, thumbnail_size))
        thumb = cv2.cvtColor(thumb, cv2.COLOR_BGR2RGB)
        photo = tk.PhotoImage(master=root, data=cv2.imencode('.png', thumb)[1].tobytes())
        
        # Image button with better styling
        btn = tk.Button(card, image=photo, command=partial(open_coloring_canvas, img_path),
                       bd=0, bg="white", activebackground="#e8f4f8", cursor="hand2",
                       relief=tk.FLAT)
        btn.image = photo
        btn.pack(padx=card_inner_padding, pady=card_inner_padding)
        
        # Drawing name with better typography
        name = os.path.basename(img_path).split('.')[0].replace('_', ' ').title()
        name_label = tk.Label(card, text=name, font=("Helvetica", card_name_font, "bold"), 
                             bg="white", fg="#2d3436")
        name_label.pack(pady=(0, 5))
        
        # Add "Click to Color" hint
        hint_label = tk.Label(card, text="Click to start coloring →", 
                             font=("Helvetica", card_hint_font), bg="white", fg="#74b9ff")
        hint_label.pack(pady=(0, 10))
    
    canvas.pack(side="left", fill="both", expand=True, padx=canvas_padding, pady=(10, 0))
    scrollbar.pack(side="right", fill="y", pady=(10, 0))
    
    # Responsive footer
    footer_height = get_responsive_size(50, screen_info, min_size=40, max_size=70)
    footer_padding = get_responsive_size(15, screen_info, min_size=10, max_size=20)
    
    # Footer with instructions
    footer_frame = tk.Frame(root, bg="#2d3436", height=footer_height)
    footer_frame.pack(fill=tk.X, side="bottom")
    footer_frame.pack_propagate(False)
    
    instructions = "💡 Tip: Click on any drawing to start coloring • Use scroll wheel in the app to access more colors • Press F11 to toggle fullscreen • Esc to exit fullscreen"
    tk.Label(footer_frame, text=instructions, 
             font=("Helvetica", footer_font), bg="#2d3436", fg="white").pack(pady=footer_padding)
    
    root.mainloop()

# ----------------- Coloring Canvas (Tkinter-based) -----------------
def open_coloring_canvas(image_path):
    # Get screen info for responsive design
    screen_info = get_screen_info()
    
    img = cv2.imread(image_path)
    original = img.copy()
    
    # Preprocess the image for better coloring results
    binary_image, outline_mask = preprocess_image(img)

    # Enhanced color palette with better organization and categories
    PALETTE = {
        # Reds & Pinks
        "Hot Pink": (180, 105, 255), "Pink": (203, 192, 255), "Rose": (180, 180, 255), 
        "Red": (0, 0, 255), "Dark Red": (0, 0, 139), "Maroon": (0, 0, 128),
        # Oranges & Yellows
        "Orange": (0, 165, 255), "Peach": (185, 218, 255), "Yellow": (0, 255, 255), 
        "Gold": (0, 215, 255), "Cream": (220, 245, 255), "Amber": (0, 191, 255),
        # Greens
        "Lime": (50, 255, 50), "Green": (0, 255, 0), "Mint": (170, 255, 195), 
        "Forest": (34, 139, 34), "Dark Green": (0, 100, 0), "Olive": (0, 128, 128),
        # Blues
        "Sky Blue": (235, 206, 135), "Blue": (255, 191, 0), "Ocean": (255, 140, 0),
        "Navy": (128, 0, 0), "Teal": (128, 128, 0), "Cyan": (255, 255, 0),
        # Purples
        "Lavender": (250, 230, 230), "Purple": (255, 0, 255), "Violet": (211, 0, 148),
        "Indigo": (130, 0, 75), "Magenta": (255, 0, 255), "Plum": (221, 160, 221),
        # Browns & Neutrals
        "Tan": (140, 180, 210), "Brown": (42, 42, 165), "Dark Brown": (19, 69, 139),
        "Gray": (128, 128, 128), "Silver": (192, 192, 192), "White": (255, 255, 255),
        # Special
        "Coral": (80, 127, 255), "Turquoise": (208, 224, 64), "Salmon": (114, 128, 250),
        "Khaki": (140, 230, 240), "Beige": (220, 245, 245)
    }
    palette_order = list(PALETTE.keys())
    current_color = PALETTE["Hot Pink"]
    history = [original.copy()]

    # Create main window
    root = tk.Toplevel()
    root.title("Color Magic - Let Your Creativity Flow!")
    
    # Start in fullscreen
    root.attributes('-fullscreen', True)
    root.configure(bg="#2d3436")
    
    # Bind F11 to toggle fullscreen and Esc to exit fullscreen
    def toggle_fullscreen(event=None):
        root.attributes('-fullscreen', not root.attributes('-fullscreen'))
    
    def exit_fullscreen(event=None):
        root.attributes('-fullscreen', False)
    
    root.bind('<F11>', toggle_fullscreen)
    root.bind('<Escape>', exit_fullscreen)

    # Responsive UI params - scale based on screen size
    h_img, w_img = img.shape[:2]
    
    # Calculate sidebar width as percentage of screen width (15-20% range)
    sidebar_width_percent = 0.18  # 18% of screen width
    sidebar_width = int(screen_info['width'] * sidebar_width_percent)
    sidebar_width = max(120, min(sidebar_width, 300))  # Clamp between 120-300px
    
    # Responsive swatch size based on sidebar width (smaller for 4 columns)
    SWATCH_SIZE = int(sidebar_width * 0.15)  # ~15% of sidebar width (reduced from 22%)
    SWATCH_SIZE = max(25, min(SWATCH_SIZE, 50))  # Clamp between 25-50px (reduced from 30-70px)
    
    # Responsive margins and spacing
    SWATCH_MARGIN = get_responsive_size(12, screen_info, min_size=8, max_size=18)
    
    # Responsive header height (increased to ensure color preview is fully visible)
    HEADER_HEIGHT = get_responsive_size(100, screen_info, min_size=80, max_size=140)
    
    # Responsive button sizes
    BUTTON_HEIGHT = get_responsive_size(55, screen_info, min_size=40, max_size=75)
    BUTTON_MARGIN = get_responsive_size(12, screen_info, min_size=8, max_size=18)
    
    buttons = ["Eraser", "Undo", "Reset", "Save"]
    button_area_height = BUTTON_HEIGHT * len(buttons) + BUTTON_MARGIN * (len(buttons) + 1)
    
    # Calculate minimum height needed for all color swatches (4 columns now)
    total_swatches = len(palette_order)
    swatches_per_column = (total_swatches + 3) // 4  # Four columns
    min_color_height = swatches_per_column * (SWATCH_SIZE + SWATCH_MARGIN) + SWATCH_MARGIN * 3
    
    # Calculate max available height for image (leave some margin for window chrome)
    max_image_height = int(screen_info['height'] * 0.95)  # 95% of screen height
    
    # Sidebar height should be the maximum of:
    # 1. Image height (but not more than screen height)
    # 2. Minimum height to fit all colors + buttons
    min_sidebar_height = min_color_height + button_area_height + HEADER_HEIGHT
    sidebar_height = max(min(h_img, max_image_height), min_sidebar_height)
    
    # Resize image to fit available space while maintaining aspect ratio
    if h_img > max_image_height:
        # Image is too tall, scale it down
        scale_factor = max_image_height / h_img
        new_width = int(w_img * scale_factor)
        new_height = max_image_height
        img = cv2.resize(img, (new_width, new_height), interpolation=cv2.INTER_LINEAR)
        original = cv2.resize(original, (new_width, new_height), interpolation=cv2.INTER_LINEAR)
        # Use INTER_NEAREST for binary images to preserve crisp edges
        binary_image = cv2.resize(binary_image, (new_width, new_height), interpolation=cv2.INTER_NEAREST)
        outline_mask = cv2.resize(outline_mask, (new_width, new_height), interpolation=cv2.INTER_NEAREST)
        # Re-threshold to ensure binary mask is truly binary after resize
        _, outline_mask = cv2.threshold(outline_mask, 127, 255, cv2.THRESH_BINARY)
        h_img, w_img = img.shape[:2]
    elif h_img < sidebar_height:
        # Image is shorter than sidebar, scale it up to match
        aspect_ratio = w_img / h_img
        new_width = int(sidebar_height * aspect_ratio)
        img = cv2.resize(img, (new_width, sidebar_height), interpolation=cv2.INTER_LINEAR)
        original = cv2.resize(original, (new_width, sidebar_height), interpolation=cv2.INTER_LINEAR)
        # Use INTER_NEAREST for binary images to preserve crisp edges
        binary_image = cv2.resize(binary_image, (new_width, sidebar_height), interpolation=cv2.INTER_NEAREST)
        outline_mask = cv2.resize(outline_mask, (new_width, sidebar_height), interpolation=cv2.INTER_NEAREST)
        # Re-threshold to ensure binary mask is truly binary after resize
        _, outline_mask = cv2.threshold(outline_mask, 127, 255, cv2.THRESH_BINARY)
        h_img, w_img = img.shape[:2]
    
    # Update sidebar_height to match image height
    sidebar_height = h_img
    
    # Recalculate color area with actual sidebar height
    # Account for button top margin
    button_top_margin = int(get_responsive_size(12, screen_info, min_size=8, max_size=18) * 1.5)
    color_area_height = sidebar_height - button_area_height - HEADER_HEIGHT - button_top_margin - SWATCH_MARGIN * 3
    max_visible_swatches = color_area_height // (SWATCH_SIZE + SWATCH_MARGIN)
    scroll_offset = 0
    
    # Responsive font scales (calculated based on sidebar width)
    def get_font_scale(base_scale):
        """Calculate responsive font scale based on sidebar width."""
        scale = (sidebar_width / 200.0) * base_scale  # Normalize to 200px sidebar
        return max(0.3, min(scale, 1.2))  # Clamp between 0.3 and 1.2
    
    font_scale_small = get_font_scale(0.5)
    font_scale_medium = get_font_scale(0.55)
    font_scale_large = get_font_scale(0.6)
    
    # Responsive line thickness
    line_thickness = max(1, int(sidebar_width / 150))
    border_thickness = max(1, int(sidebar_width / 120))

    # Create main container
    main_container = tk.Frame(root, bg="#2d3436")
    main_container.pack(fill=tk.BOTH, expand=True)
    
    # Create sidebar
    sidebar_frame = tk.Frame(main_container, bg="#f5f6fa", width=sidebar_width)
    sidebar_frame.pack(side=tk.LEFT, fill=tk.Y)
    sidebar_frame.pack_propagate(False)
        
    # Header section for current color indicator
    header_frame = tk.Frame(sidebar_frame, bg="white", height=HEADER_HEIGHT)
    header_frame.pack(fill=tk.X, pady=0)
    header_frame.pack_propagate(False)
        
    # Current color label
    color_label_font = get_responsive_font_size(10, screen_info)
    tk.Label(header_frame, text="Current Color:", 
             font=("Helvetica", color_label_font), bg="white", fg="#2d3436").pack(pady=(SWATCH_MARGIN, 5))
    
    # Rectangular preview area that fills with the selected color
    preview_frame_height = max(int(HEADER_HEIGHT * 0.55), SWATCH_MARGIN * 2 + 40)
    preview_container = tk.Frame(header_frame, bg="#dfe6e9", height=preview_frame_height,
                                 highlightbackground="#b2bec3", highlightthickness=1)
    preview_container.pack(fill=tk.X, padx=SWATCH_MARGIN, pady=(0, SWATCH_MARGIN))
    preview_container.pack_propagate(False)
    
    preview_color_frame = tk.Frame(preview_container, bg="white")
    preview_color_frame.pack(fill=tk.BOTH, expand=True, padx=6, pady=6)
    
    def update_color_preview():
        color_hex = f"#{current_color[2]:02x}{current_color[1]:02x}{current_color[0]:02x}"
        preview_color_frame.config(bg=color_hex)
    
    update_color_preview()
        
    # Color palette section with scrollable frame
    palette_label_font = get_responsive_font_size(11, screen_info)
    tk.Label(sidebar_frame, text="Color Palette", 
            font=("Helvetica", palette_label_font, "bold"), bg="#f5f6fa", fg="#2d3436").pack(pady=(SWATCH_MARGIN, 5))
    
    # Divider line
    divider = tk.Frame(sidebar_frame, bg="#b2bec3", height=1)
    divider.pack(fill=tk.X, padx=SWATCH_MARGIN, pady=(0, SWATCH_MARGIN))
    
    # Scrollable color palette
    color_canvas = tk.Canvas(sidebar_frame, bg="#f5f6fa", highlightthickness=0)
    color_scrollbar = ttk.Scrollbar(sidebar_frame, orient="vertical", command=color_canvas.yview)
    color_scrollable = tk.Frame(color_canvas, bg="#f5f6fa")
    
    color_scrollable.bind(
        "<Configure>",
        lambda e: color_canvas.configure(scrollregion=color_canvas.bbox("all"))
    )
    
    color_canvas.create_window((0, 0), window=color_scrollable, anchor="nw")
    color_canvas.configure(yscrollcommand=color_scrollbar.set)
    
    # Create color swatches in four columns
    swatch_buttons = {}
    for i, key in enumerate(palette_order):
        col = i % 4  # Four columns
        row = i // 4
        
        swatch_frame = tk.Frame(color_scrollable, bg="#f5f6fa")
        swatch_frame.grid(row=row, column=col, padx=SWATCH_MARGIN//3, pady=SWATCH_MARGIN//3)
        
        color_hex = f"#{PALETTE[key][2]:02x}{PALETTE[key][1]:02x}{PALETTE[key][0]:02x}"
        
        # Create circular button using Canvas
        swatch_canvas = tk.Canvas(swatch_frame, width=SWATCH_SIZE, height=SWATCH_SIZE, 
                                 bg="#f5f6fa", highlightthickness=0, cursor="hand2")
        swatch_canvas.pack()
        
        # Draw shadow
        shadow_offset = max(1, int(SWATCH_SIZE * 0.04))
        swatch_canvas.create_oval(shadow_offset, shadow_offset, 
                                 SWATCH_SIZE - shadow_offset, SWATCH_SIZE - shadow_offset,
                                 fill="#c8c8c8", outline="")
        
        # Draw main circle
        border_thick = max(1, int(SWATCH_SIZE * 0.04))
        swatch_canvas.create_oval(border_thick, border_thick, 
                                 SWATCH_SIZE - border_thick, SWATCH_SIZE - border_thick,
                                 fill=color_hex, outline="#969696", width=border_thick)
        
        def make_color_selector(color_key, canvas_widget):
            def select_color(event=None):
                nonlocal current_color
                current_color = PALETTE[color_key]
                update_color_preview()
                update_swatch_selection()
            canvas_widget.bind("<Button-1>", select_color)
            return select_color
        
        make_color_selector(key, swatch_canvas)
        swatch_buttons[key] = swatch_canvas
    
    # Initial swatch selection display
    def update_swatch_selection():
        for key, canvas_widget in swatch_buttons.items():
            canvas_widget.delete("all")
            color_hex = f"#{PALETTE[key][2]:02x}{PALETTE[key][1]:02x}{PALETTE[key][0]:02x}"
            shadow_offset = max(1, int(SWATCH_SIZE * 0.04))
            border_thick = max(1, int(SWATCH_SIZE * 0.04))
            
            # Shadow
            canvas_widget.create_oval(shadow_offset, shadow_offset, 
                                     SWATCH_SIZE - shadow_offset, SWATCH_SIZE - shadow_offset,
                                     fill="#c8c8c8", outline="")
            
            # Main circle
            canvas_widget.create_oval(border_thick, border_thick, 
                                     SWATCH_SIZE - border_thick, SWATCH_SIZE - border_thick,
                                     fill=color_hex, outline="#969696", width=border_thick)
            
            # Selection ring
            if PALETTE[key] == current_color:
                ring_offset = max(3, int(SWATCH_SIZE * 0.11))
                ring_thick = max(2, int(SWATCH_SIZE * 0.09))
                canvas_widget.create_oval(border_thick - ring_offset, border_thick - ring_offset,
                                         SWATCH_SIZE - border_thick + ring_offset, SWATCH_SIZE - border_thick + ring_offset,
                                         outline="#6c5ce7", width=ring_thick)
    
    # Initialize swatch selection display
    update_swatch_selection()
    
    color_canvas.pack(fill=tk.BOTH, expand=True, padx=SWATCH_MARGIN, pady=SWATCH_MARGIN)
    color_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    # Buttons section
    button_frame = tk.Frame(sidebar_frame, bg="#f5f6fa")
    button_frame.pack(fill=tk.X, padx=SWATCH_MARGIN, pady=(button_top_margin, SWATCH_MARGIN))
    
    button_colors = {
        "Eraser": "#f5f5f5",
        "Undo": "#ffe0b2",
        "Reset": "#ffcdd2",
        "Save": "#c8e6c9"
    }
    
    button_text_colors = {
        "Eraser": "#424242",
        "Undo": "#e65100",
        "Reset": "#c62828",
        "Save": "#2e7d32"
    }
        
    button_font = get_responsive_font_size(10, screen_info)
    
    def reset_image():
        nonlocal img, history
        history = [original.copy()]
        img = original.copy()
        update_image_display()
        show_message("✓ Image has been reset to original!", "success")
    
    def undo_action():
        nonlocal img
        if len(history) > 1:
            history.pop()
            img = history[-1].copy()
            update_image_display()
            show_message("✓ Undone!", "success")
        else:
            show_message("⚠ Nothing to undo!", "warning")
    
    def set_eraser():
        nonlocal current_color
        current_color = (255, 255, 255)
        update_color_preview()
        update_swatch_selection()
    
    def save_image():
        nonlocal img
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"colored_image_{timestamp}.png"
        filetypes = [
            ("PNG Image", "*.png"),
            ("JPEG Image", "*.jpg;*.jpeg"),
            ("All Files", "*.*")
        ]
        filepath = filedialog.asksaveasfilename(
            parent=root,
            title="Save Colored Image",
            defaultextension=".png",
            initialfile=default_name,
            filetypes=filetypes
        )
        
        if not filepath:
            show_message("ℹ Save cancelled.", "info")
            return
        
        image_to_save = img
        if not image_to_save.flags['C_CONTIGUOUS']:
            image_to_save = np.ascontiguousarray(image_to_save)
        
        try:
            success = cv2.imwrite(filepath, image_to_save)
        except Exception as exc:
            show_message(f"⚠ Failed to save: {exc}", "warning")
            return
        
        if success:
            show_message(f"✓ Saved as {os.path.basename(filepath)}", "success")
        else:
            show_message("⚠ Unable to write the image file.", "warning")
    
    for name in buttons:
        btn = tk.Button(button_frame, text=name, 
                       font=("Helvetica", button_font, "bold"),
                       bg=button_colors[name], fg=button_text_colors[name],
                       activebackground=button_colors[name], activeforeground=button_text_colors[name],
                       relief=tk.FLAT, bd=0, cursor="hand2",
                       height=2)
        
        if name == "Reset":
            btn.config(command=reset_image)
        elif name == "Undo":
            btn.config(command=undo_action)
        elif name == "Eraser":
            btn.config(command=set_eraser)
        elif name == "Save":
            btn.config(command=save_image)
        
        btn.pack(fill=tk.X, pady=BUTTON_MARGIN//2)
    
    # Image display area with centering
    image_frame = tk.Frame(main_container, bg="#2d3436")
    image_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    
    # Create canvas for image display with scrollbars
    image_canvas = tk.Canvas(image_frame, bg="#2d3436", highlightthickness=0)
    image_scrollbar_v = ttk.Scrollbar(image_frame, orient="vertical", command=image_canvas.yview)
    image_scrollbar_h = ttk.Scrollbar(image_frame, orient="horizontal", command=image_canvas.xview)
    
    image_canvas.configure(yscrollcommand=image_scrollbar_v.set, xscrollcommand=image_scrollbar_h.set)
    
    image_canvas.grid(row=0, column=0, sticky="nsew")
    image_scrollbar_v.grid(row=0, column=1, sticky="ns")
    image_scrollbar_h.grid(row=1, column=0, sticky="ew")
    
    image_frame.grid_rowconfigure(0, weight=1)
    image_frame.grid_columnconfigure(0, weight=1)
    
    # Status message label for notifications (non-blocking)
    status_label = tk.Label(image_frame, text="", bg="#2d3436", fg="#ff6b6b", 
                            font=("Helvetica", get_responsive_font_size(12, screen_info), "bold"))
    status_label.grid(row=2, column=0, pady=5)
    
    def show_message(message, message_type="warning"):
        """Show a non-blocking message that auto-hides after 2 seconds.
        
        Args:
            message: The message text to display
            message_type: "warning" (red), "success" (green), or "info" (blue)
        """
        if message_type == "success":
            status_label.config(fg="#51cf66")  # Green
        elif message_type == "info":
            status_label.config(fg="#74b9ff")  # Blue
        else:  # warning
            status_label.config(fg="#ff6b6b")  # Red
        
        status_label.config(text=message)
        status_label.after(2000, lambda: status_label.config(text=""))
    
    def show_warning(message):
        """Show a non-blocking warning message (for backward compatibility)."""
        show_message(message, "warning")
    
    # Convert BGR to RGB for display
    display_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    display_img_pil = Image.fromarray(display_img)
    display_img_tk = ImageTk.PhotoImage(display_img_pil)
    
    # Store image dimensions for centering
    img_width, img_height = display_img_pil.size
    
    # Center the image initially
    def center_image():
        """Center the image on the canvas."""
        canvas_width = image_canvas.winfo_width()
        canvas_height = image_canvas.winfo_height()
        if canvas_width > 1 and canvas_height > 1:  # Canvas must be visible
            x = (canvas_width - img_width) // 2
            y = (canvas_height - img_height) // 2
            image_canvas.coords("image", x, y)
    
    image_canvas.create_image(0, 0, anchor=tk.NW, image=display_img_tk, tags="image")
    image_canvas.image = display_img_tk  # Keep a reference
    image_canvas.configure(scrollregion=image_canvas.bbox("all"))
                
    # Center image after canvas is drawn
    image_canvas.after(100, center_image)
    
    def update_image_display():
        nonlocal display_img_tk, img_width, img_height
        # Work with a local copy to ensure contiguous array
        # Ensure image is contiguous and uint8 before conversion
        working_img = img
        if not working_img.flags['C_CONTIGUOUS']:
            working_img = np.ascontiguousarray(working_img)
        if working_img.dtype != np.uint8:
            working_img = np.clip(working_img, 0, 255).astype(np.uint8)
        
        display_img = cv2.cvtColor(working_img, cv2.COLOR_BGR2RGB)
        
        # Ensure RGB image is contiguous before PIL conversion
        if not display_img.flags['C_CONTIGUOUS']:
            display_img = np.ascontiguousarray(display_img)
        
        display_img_pil = Image.fromarray(display_img)
        display_img_tk = ImageTk.PhotoImage(display_img_pil)
        img_width, img_height = display_img_pil.size  # Update dimensions
        image_canvas.delete("image")
        # Center the image
        canvas_width = image_canvas.winfo_width()
        canvas_height = image_canvas.winfo_height()
        if canvas_width > 1 and canvas_height > 1:
            x = (canvas_width - img_width) // 2
            y = (canvas_height - img_height) // 2
            image_canvas.create_image(x, y, anchor=tk.NW, image=display_img_tk, tags="image")
        else:
            image_canvas.create_image(0, 0, anchor=tk.NW, image=display_img_tk, tags="image")
        image_canvas.image = display_img_tk
        image_canvas.configure(scrollregion=image_canvas.bbox("all"))
    
    def on_canvas_click(event):
        nonlocal img, history
        # Get click coordinates relative to canvas
        canvas_x = int(image_canvas.canvasx(event.x))
        canvas_y = int(image_canvas.canvasy(event.y))
        
        # Get image position on canvas (accounting for centering)
        canvas_width = image_canvas.winfo_width()
        canvas_height = image_canvas.winfo_height()
        if canvas_width > 1 and canvas_height > 1:
            img_x = (canvas_width - img_width) // 2
            img_y = (canvas_height - img_height) // 2
        else:
            img_x, img_y = 0, 0
        
        # Convert canvas coordinates to image coordinates
        x = canvas_x - img_x
        y = canvas_y - img_y
        
        # Check bounds
        if 0 <= x < w_img and 0 <= y < h_img:
            # Check if clicking on a valid region (not on black lines)
            h_bin, w_bin = binary_image.shape[:2]
            if y < h_bin and x < w_bin:
                pixel_value = binary_image[y, x] if len(binary_image.shape) == 2 else binary_image[y, x, 0]
                if pixel_value < 50:  # Clicking on a black line
                    show_warning("⚠ Please click inside a region, not on the outline.")
                    return
            
            history.append(img.copy())
            if len(history) > 20:  # Limit history
                history.pop(0)
            
            # Enhanced flood fill with better tolerance
            mask = np.zeros((h_img + 2, w_img + 2), np.uint8)
            tolerance = 10
            cv2.floodFill(img, mask, (x, y), current_color, 
                         (tolerance, tolerance, tolerance), 
                         (tolerance, tolerance, tolerance))
            
            # Ensure image is contiguous after flood fill
            if not img.flags['C_CONTIGUOUS']:
                img = np.ascontiguousarray(img)
            
            # Preserve the original outlines after coloring
            img = preserve_outlines(img, outline_mask, original)
            
            # Ensure final image is contiguous before display update
            if not img.flags['C_CONTIGUOUS']:
                img = np.ascontiguousarray(img)
            
            update_image_display()
        else:
            # Clicked outside the image
            show_warning("⚠ Please click inside the image region.")
    
    image_canvas.bind("<Button-1>", on_canvas_click)
    
    # Handle window resize - recenter image
    def on_resize(event):
        if event.widget == root:
            image_canvas.after(50, center_image)  # Delay to ensure canvas is updated
    
    root.bind('<Configure>', on_resize)
    
    root.mainloop()

# Launch
if __name__ == "__main__":
    launch_landing_page()
