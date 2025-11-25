"""
Color Magic - Interactive Coloring Book Application
=====================================================
An enhanced coloring book application with improved flood fill algorithm
and modern UI design.

Features:
- Advanced preprocessing for better region detection
- Outline preservation to maintain crisp edges
- Interactive color palette with 30+ colors
- Undo/Redo functionality
- Modern, responsive UI
- Keyboard shortcuts for quick actions
- Automatic timestamped saves

Authors: Ain e Muhammad, Shreya Amagowni, Vaishnavi Bachhav, Leeshma Adari
Date: November 2025

Enhanced with preprocessing logic from color_fill.py for superior coloring results.
"""

import cv2
import numpy as np
import tkinter as tk
from tkinter import ttk
from functools import partial
import os

DRAWINGS_FOLDER = "./images"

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
    
    # Create outline mask for preservation
    outline_mask = final_binary.copy()
    
    return final_binary, outline_mask

def preserve_outlines(colored_image, outline_mask):
    """
    Overlay the original black outlines on top of the colored image.
    """
    # Invert the outline mask so lines are white (255) and regions are black (0)
    lines = cv2.bitwise_not(outline_mask)
    
    # Apply black color where the lines are
    final_image = colored_image.copy()
    final_image[lines == 255] = [0, 0, 0]  # Black outlines
    
    return final_image

# ----------------- Landing Page -----------------
def get_drawings():
    return [os.path.join(DRAWINGS_FOLDER,f) for f in os.listdir(DRAWINGS_FOLDER) if f.lower().endswith(('.png','.jpg','.jpeg'))]

def launch_landing_page():
    root = tk.Tk()
    root.title("Color Magic - Interactive Coloring Book")
    root.geometry("1200x800")
    root.configure(bg="#f8f9fa")
    
    # Header with modern gradient effect
    header_frame = tk.Frame(root, bg="#6c5ce7", height=120)
    header_frame.pack(fill=tk.X)
    header_frame.pack_propagate(False)
    
    tk.Label(header_frame, text="🎨 Color Magic", 
             font=("Helvetica", 36, "bold"), bg="#6c5ce7", fg="white").pack(pady=20)
    tk.Label(header_frame, text="Interactive Coloring Book Application", 
             font=("Helvetica", 12), bg="#6c5ce7", fg="#dfe6e9").pack()
    
    # Info banner with instructions
    info_frame = tk.Frame(root, bg="#74b9ff", height=60)
    info_frame.pack(fill=tk.X)
    info_frame.pack_propagate(False)
    
    tk.Label(info_frame, text="💡 Choose your favorite drawing below and bring it to life with colors!", 
             font=("Helvetica", 13, "italic"), bg="#74b9ff", fg="white").pack(pady=18)
    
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
        tk.Label(scrollable_frame, 
                text="No drawings found in the images folder.\nPlease add some images to get started!",
                font=("Helvetica", 14), bg="#f8f9fa", fg="#636e72", justify=tk.CENTER).pack(pady=100)
    
    for i, img_path in enumerate(drawings):
        # Create modern card frame for each drawing
        card_container = tk.Frame(scrollable_frame, bg="#f8f9fa")
        card_container.grid(row=i//3, column=i%3, padx=25, pady=25)
        
        card = tk.Frame(card_container, bg="white", relief=tk.FLAT, bd=0, 
                       highlightbackground="#b2bec3", highlightthickness=1)
        card.pack(padx=5, pady=5)
        
        # Add hover effect simulation with a shadow frame
        shadow = tk.Frame(card_container, bg="#dfe6e9")
        shadow.place(x=8, y=8, relwidth=1, relheight=1)
        card.lift()
        
        thumb = cv2.imread(img_path)
        thumb = cv2.resize(thumb, (200, 200))
        thumb = cv2.cvtColor(thumb, cv2.COLOR_BGR2RGB)
        photo = tk.PhotoImage(master=root, data=cv2.imencode('.png', thumb)[1].tobytes())
        
        # Image button with better styling
        btn = tk.Button(card, image=photo, command=partial(open_coloring_canvas, img_path),
                       bd=0, bg="white", activebackground="#e8f4f8", cursor="hand2",
                       relief=tk.FLAT)
        btn.image = photo
        btn.pack(padx=15, pady=15)
        
        # Drawing name with better typography
        name = os.path.basename(img_path).split('.')[0].replace('_', ' ').title()
        name_label = tk.Label(card, text=name, font=("Helvetica", 12, "bold"), 
                             bg="white", fg="#2d3436")
        name_label.pack(pady=(0, 5))
        
        # Add "Click to Color" hint
        hint_label = tk.Label(card, text="Click to start coloring →", 
                             font=("Helvetica", 9), bg="white", fg="#74b9ff")
        hint_label.pack(pady=(0, 10))
    
    canvas.pack(side="left", fill="both", expand=True, padx=20, pady=(10, 0))
    scrollbar.pack(side="right", fill="y", pady=(10, 0))
    
    # Footer with instructions
    footer_frame = tk.Frame(root, bg="#2d3436", height=50)
    footer_frame.pack(fill=tk.X, side="bottom")
    footer_frame.pack_propagate(False)
    
    instructions = "💡 Tip: Click on any drawing to start coloring • Use scroll wheel in the app to access more colors"
    tk.Label(footer_frame, text=instructions, 
             font=("Helvetica", 10), bg="#2d3436", fg="white").pack(pady=15)
    
    root.mainloop()

# ----------------- Coloring Canvas -----------------
def open_coloring_canvas(image_path):
    img = cv2.imread(image_path)
    original = img.copy()
    
    # Preprocess the image for better coloring results
    binary_image, outline_mask = preprocess_image(img)

    # Enhanced color palette with better organization and categories
    PALETTE = {
        # Reds & Pinks
        "Hot Pink": (180, 105, 255), "Pink": (203, 192, 255), "Rose": (180, 180, 255), 
        "Red": (0, 0, 255), "Dark Red": (0, 0, 139),
        # Oranges & Yellows
        "Orange": (0, 165, 255), "Peach": (185, 218, 255), "Yellow": (0, 255, 255), 
        "Gold": (0, 215, 255), "Cream": (220, 245, 255),
        # Greens
        "Lime": (50, 255, 50), "Green": (0, 255, 0), "Mint": (170, 255, 195), 
        "Forest": (34, 139, 34), "Dark Green": (0, 100, 0),
        # Blues
        "Sky Blue": (235, 206, 135), "Blue": (255, 191, 0), "Ocean": (255, 140, 0),
        "Navy": (128, 0, 0), "Teal": (128, 128, 0),
        # Purples
        "Lavender": (250, 230, 230), "Purple": (255, 0, 255), "Violet": (211, 0, 148),
        "Indigo": (130, 0, 75), "Magenta": (255, 0, 255),
        # Browns & Neutrals
        "Tan": (140, 180, 210), "Brown": (42, 42, 165), "Dark Brown": (19, 69, 139),
        "Gray": (128, 128, 128), "Silver": (192, 192, 192), "White": (255, 255, 255),
        # Special
        "Coral": (80, 127, 255), "Turquoise": (208, 224, 64), "Salmon": (114, 128, 250)
    }
    palette_order = list(PALETTE.keys())
    current_color = PALETTE["Hot Pink"]
    brush_size = 2

    # UI params - enhanced design with FIXED height calculation
    h_img, w_img = img.shape[:2]
    SWATCH_SIZE = 45
    SWATCH_MARGIN = 12
    sidebar_width = SWATCH_SIZE * 2 + SWATCH_MARGIN * 3
    HEADER_HEIGHT = 80  # Height for current color indicator
    
    # Calculate required button area
    BUTTON_HEIGHT = 55
    BUTTON_MARGIN = 12
    buttons = ["Eraser", "Undo", "Reset", "Save"]
    button_area_height = BUTTON_HEIGHT * len(buttons) + BUTTON_MARGIN * (len(buttons) + 1)
    
    # Calculate minimum height needed for all color swatches
    total_swatches = len(palette_order)
    swatches_per_column = (total_swatches + 1) // 2  # Two columns
    min_color_height = swatches_per_column * (SWATCH_SIZE + SWATCH_MARGIN) + SWATCH_MARGIN * 3
    
    # Sidebar height should be the maximum of:
    # 1. Image height
    # 2. Minimum height to fit all colors + buttons
    min_sidebar_height = min_color_height + button_area_height
    sidebar_height = max(h_img, min_sidebar_height)
    
    # Resize image to match sidebar height if image is shorter
    if h_img < sidebar_height:
        aspect_ratio = w_img / h_img
        new_width = int(sidebar_height * aspect_ratio)
        img = cv2.resize(img, (new_width, sidebar_height))
        original = cv2.resize(original, (new_width, sidebar_height))
        h_img, w_img = img.shape[:2]
    
    # Recalculate color area with actual sidebar height
    color_area_height = sidebar_height - button_area_height - SWATCH_MARGIN * 3
    max_visible_swatches = color_area_height // (SWATCH_SIZE + SWATCH_MARGIN)
    scroll_offset = 0
    history = [original.copy()]

    # Display with modern styling and enhanced UI
    def create_display_image():
        nonlocal scroll_offset
        # Sidebar with gradient-like effect
        sidebar = np.ones((sidebar_height, sidebar_width, 3), dtype=np.uint8) * 245
        
        # Add subtle gradient
        for i in range(sidebar_height):
            factor = 245 - int(i / sidebar_height * 15)
            sidebar[i, :] = [factor, factor, factor]
        
        # Add header section for current color indicator
        cv2.rectangle(sidebar, (0, 0), (sidebar_width, HEADER_HEIGHT), (255, 255, 255), -1)
        cv2.rectangle(sidebar, (0, 0), (sidebar_width, HEADER_HEIGHT), (180, 180, 180), 2)
        
        # Current color indicator
        cv2.putText(sidebar, "Current Color:", (SWATCH_MARGIN, 25),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (50, 50, 50), 1)
        
        # Large color preview circle
        preview_center = (sidebar_width // 2, 55)
        cv2.circle(sidebar, preview_center, 22, (200, 200, 200), -1)  # Shadow
        cv2.circle(sidebar, (preview_center[0] - 2, preview_center[1] - 2), 22, current_color, -1)
        cv2.circle(sidebar, (preview_center[0] - 2, preview_center[1] - 2), 22, (100, 100, 100), 2)
        
        # Color palette title
        palette_start_y = HEADER_HEIGHT + 15
        cv2.putText(sidebar, "Color Palette", (SWATCH_MARGIN, palette_start_y),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.55, (80, 80, 80), 2)
        cv2.line(sidebar, (SWATCH_MARGIN, palette_start_y + 5), 
                (sidebar_width - SWATCH_MARGIN, palette_start_y + 5), (200, 200, 200), 1)
        
        start_idx = scroll_offset
        end_idx = min(len(palette_order), scroll_offset + max_visible_swatches)

        # Draw swatches with modern style in TWO COLUMNS
        for i, key in enumerate(palette_order[start_idx:end_idx]):
            col = i % 2  # Two columns
            row = i // 2
            cx = SWATCH_MARGIN + col * (SWATCH_SIZE + SWATCH_MARGIN) + SWATCH_SIZE // 2
            cy = palette_start_y + 25 + row * (SWATCH_SIZE + SWATCH_MARGIN) + SWATCH_SIZE // 2
            color = PALETTE[key]
            
            # Shadow effect
            cv2.circle(sidebar, (cx + 2, cy + 2), SWATCH_SIZE // 2, (200, 200, 200), -1)
            # Main color circle
            cv2.circle(sidebar, (cx, cy), SWATCH_SIZE // 2, color, -1)
            # Border
            cv2.circle(sidebar, (cx, cy), SWATCH_SIZE // 2, (150, 150, 150), 2)
            
            # Selected indicator with animated ring effect
            if PALETTE[key] == current_color:
                cv2.circle(sidebar, (cx, cy), SWATCH_SIZE // 2 + 5, (108, 92, 231), 4)
                cv2.circle(sidebar, (cx, cy), SWATCH_SIZE // 2 + 8, (108, 92, 231), 1)

        # Draw buttons with modern style and icons
        button_y_start = sidebar_height - button_area_height + BUTTON_MARGIN
        button_colors = {
            "Eraser": (245, 245, 245),
            "Undo": (255, 190, 118),
            "Reset": (255, 118, 117),
            "Save": (85, 239, 196)
        }
        
        button_icons = {
            "Eraser": "⌫",
            "Undo": "↶",
            "Reset": "⟲",
            "Save": "💾"
        }
        
        for i, name in enumerate(buttons):
            x0 = SWATCH_MARGIN
            y0 = button_y_start + i * (BUTTON_HEIGHT + BUTTON_MARGIN)
            x1 = x0 + sidebar_width - SWATCH_MARGIN * 2
            y1 = y0 + BUTTON_HEIGHT
            
            # Button shadow
            cv2.rectangle(sidebar, (x0 + 3, y0 + 3), (x1 + 3, y1 + 3), (180, 180, 180), -1)
            
            # Button background with color
            btn_color = button_colors.get(name, (220, 220, 220))
            cv2.rectangle(sidebar, (x0, y0), (x1, y1), btn_color, -1)
            # Border with darker color
            border_color = (80, 80, 80) if name != "Save" else (40, 120, 80)
            cv2.rectangle(sidebar, (x0, y0), (x1, y1), border_color, 2)
            # Rounded corners effect
            cv2.circle(sidebar, (x0 + 5, y0 + 5), 5, btn_color, -1)
            cv2.circle(sidebar, (x1 - 5, y0 + 5), 5, btn_color, -1)
            cv2.circle(sidebar, (x0 + 5, y1 - 5), 5, btn_color, -1)
            cv2.circle(sidebar, (x1 - 5, y1 - 5), 5, btn_color, -1)
            
            # Text with better positioning
            text_color = (50, 50, 50) if name != "Save" else (20, 80, 50)
            text = f"{button_icons.get(name, '')} {name}"
            cv2.putText(sidebar, text, (x0 + 12, y0 + BUTTON_HEIGHT // 2 + 7),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, text_color, 2)

        return np.hstack((sidebar, img))

    # Mouse callback with improved flood fill
    def mouse_callback(event, x, y, flags, param):
        nonlocal current_color, scroll_offset, img, history
        
        if event == cv2.EVENT_LBUTTONDOWN:
            if x < sidebar_width:
                start_idx = scroll_offset
                end_idx = min(len(palette_order), scroll_offset + max_visible_swatches)
                
                palette_start_y = HEADER_HEIGHT + 15
                
                # Swatches (two columns) - updated y calculation
                for i, key in enumerate(palette_order[start_idx:end_idx]):
                    col = i % 2
                    row = i // 2
                    cx = SWATCH_MARGIN + col * (SWATCH_SIZE + SWATCH_MARGIN) + SWATCH_SIZE // 2
                    cy = palette_start_y + 25 + row * (SWATCH_SIZE + SWATCH_MARGIN) + SWATCH_SIZE // 2
                    if (x - cx) ** 2 + (y - cy) ** 2 <= (SWATCH_SIZE // 2) ** 2:
                        current_color = PALETTE[key]
                        return
                
                # Buttons
                button_y_start = sidebar_height - button_area_height + BUTTON_MARGIN
                for i, name in enumerate(buttons):
                    x0 = SWATCH_MARGIN
                    y0 = button_y_start + i * (BUTTON_HEIGHT + BUTTON_MARGIN)
                    x1 = x0 + sidebar_width - SWATCH_MARGIN * 2
                    y1 = y0 + BUTTON_HEIGHT
                    if x0 <= x <= x1 and y0 <= y <= y1:
                        if name == "Reset":
                            history = [original.copy()]
                            img[:] = original.copy()
                        elif name == "Undo":
                            if len(history) > 1:
                                history.pop()
                                img[:] = history[-1].copy()
                        elif name == "Eraser":
                            current_color = (255, 255, 255)
                        elif name == "Save":
                            # Save with timestamp to avoid overwriting
                            from datetime import datetime
                            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                            filename = f"colored_image_{timestamp}.png"
                            cv2.imwrite(filename, img)
                            print(f"✓ Saved as {filename}")
                        return
            else:
                x_img = x - sidebar_width
                h, w = img.shape[:2]
                if 0 <= x_img < w and 0 <= y < h:
                    # Check if clicking on a valid region (not on black lines)
                    h_bin, w_bin = binary_image.shape[:2]
                    if y < h_bin and x_img < w_bin:
                        pixel_value = binary_image[y, x_img] if len(binary_image.shape) == 2 else binary_image[y, x_img, 0]
                        if pixel_value < 50:  # Clicking on a black line
                            print("⚠ Clicked on outline. Please click inside a region.")
                            return
                    
                    history.append(img.copy())
                    if len(history) > 20:  # Limit history
                        history.pop(0)
                    
                    # Enhanced flood fill with better tolerance
                    mask = np.zeros((h + 2, w + 2), np.uint8)
                    tolerance = 10  # Increased tolerance for better results
                    cv2.floodFill(img, mask, (x_img, y), current_color, 
                                 (tolerance, tolerance, tolerance), 
                                 (tolerance, tolerance, tolerance))
                    
                    # Preserve outlines after coloring
                    img[:] = preserve_outlines(img, outline_mask)

        # Scroll palette
        if event == cv2.EVENT_MOUSEWHEEL:
            if x < sidebar_width:  # Only scroll when mouse is over sidebar
                if flags > 0:
                    scroll_offset = max(0, scroll_offset - 2)
                else:
                    max_scroll = max(0, len(palette_order) - max_visible_swatches)
                    scroll_offset = min(max_scroll, scroll_offset + 2)

    window_name = "Color Magic - Let Your Creativity Flow!"
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    cv2.setMouseCallback(window_name, mouse_callback)
    
    print("\n" + "="*60)
    print("🎨 COLOR MAGIC - CONTROLS")
    print("="*60)
    print("🖱️  Click on a region to fill it with the selected color")
    print("🎨 Click on color circles to select a color")
    print("🔘 Buttons: Eraser | Undo | Reset | Save")
    print("🖱️  Scroll wheel over palette to see more colors")
    print("⌨️  Keyboard Shortcuts:")
    print("   • 'Q' or 'ESC' - Quit")
    print("   • 'U' - Undo")
    print("   • 'R' - Reset")
    print("   • 'S' - Save")
    print("   • 'E' - Eraser (white)")
    print("="*60 + "\n")
    
    while True:
        display_img = create_display_image()
        cv2.imshow(window_name, display_img)
        key = cv2.waitKey(1) & 0xFF
        
        # Keyboard shortcuts
        if key == ord('q') or key == 27:  # 'q' or ESC
            break
        elif key == ord('u'):  # Undo
            if len(history) > 1:
                history.pop()
                img[:] = history[-1].copy()
        elif key == ord('r'):  # Reset
            history = [original.copy()]
            img[:] = original.copy()
        elif key == ord('s'):  # Save
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"colored_image_{timestamp}.png"
            cv2.imwrite(filename, img)
            print(f"✓ Saved as {filename}")
        elif key == ord('e'):  # Eraser
            current_color = (255, 255, 255)
    
    cv2.destroyAllWindows()

# Launch
launch_landing_page()


