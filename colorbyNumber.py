import cv2
import numpy as np
import tkinter as tk
from tkinter import ttk
from tkinter import simpledialog
from functools import partial
import os

DRAWINGS_FOLDER = "./images"

# ----------------- Landing Page -----------------
def get_drawings():
    return [os.path.join(DRAWINGS_FOLDER,f) for f in os.listdir(DRAWINGS_FOLDER) if f.lower().endswith(('.png','.jpg','.jpeg'))]

def launch_landing_page():
    root = tk.Tk()
    root.title("🎨 Color Magic")
    root.geometry("1100x750")
    root.configure(bg="#f8f9fa")
    
    # Header with gradient effect simulation
    header_frame = tk.Frame(root, bg="#6c5ce7", height=100)
    header_frame.pack(fill=tk.X)
    header_frame.pack_propagate(False)
    
    tk.Label(header_frame, text="🎨 Color Magic", 
             font=("Helvetica", 32, "bold"), bg="#6c5ce7", fg="white").pack(pady=25)
    
    # Subtitle
    tk.Label(root, text="Choose your favorite drawing and bring it to life!", 
             font=("Helvetica", 14), bg="#f8f9fa", fg="#636e72").pack(pady=15)
    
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
    for i, img_path in enumerate(drawings):
        # Create card frame for each drawing
        card = tk.Frame(scrollable_frame, bg="white", relief=tk.RAISED, bd=0, 
                       highlightbackground="#dfe6e9", highlightthickness=2)
        card.grid(row=i//4, column=i%4, padx=20, pady=20)
        
        thumb = cv2.imread(img_path)
        thumb = cv2.resize(thumb, (180, 180))
        thumb = cv2.cvtColor(thumb, cv2.COLOR_BGR2RGB)
        photo = tk.PhotoImage(master=root, data=cv2.imencode('.png', thumb)[1].tobytes())
        
        btn = tk.Button(card, image=photo, command=partial(open_coloring_canvas, img_path),
                       bd=0, bg="white", activebackground="#f0f0f0", cursor="hand2")
        btn.image = photo
        btn.pack(padx=10, pady=10)
        
        # Drawing name
        name = os.path.basename(img_path).split('.')[0].replace('_', ' ').title()
        tk.Label(card, text=name, font=("Helvetica", 11, "bold"), 
                bg="white", fg="#2d3436").pack(pady=(0, 10))
    
    canvas.pack(side="left", fill="both", expand=True, padx=20, pady=10)
    scrollbar.pack(side="right", fill="y")
    
    root.mainloop()

# ----------------- Coloring Canvas -----------------
def open_coloring_canvas(image_path):
    img = cv2.imread(image_path)
    original = img.copy()

    # Enhanced color palette with better organization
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

    # Display with modern styling
    def create_display_image():
        nonlocal scroll_offset
        # Sidebar with gradient-like effect
        sidebar = np.ones((sidebar_height, sidebar_width, 3), dtype=np.uint8) * 250
        
        # Add subtle gradient
        for i in range(sidebar_height):
            factor = 250 - int(i / sidebar_height * 10)
            sidebar[i, :] = [factor, factor, factor]
        
        start_idx = scroll_offset
        end_idx = min(len(palette_order), scroll_offset + max_visible_swatches)

        # Draw swatches with modern style in TWO COLUMNS
        for i, key in enumerate(palette_order[start_idx:end_idx]):
            col = i % 2  # Two columns
            row = i // 2
            cx = SWATCH_MARGIN + col * (SWATCH_SIZE + SWATCH_MARGIN) + SWATCH_SIZE // 2
            cy = SWATCH_MARGIN * 2 + row * (SWATCH_SIZE + SWATCH_MARGIN) + SWATCH_SIZE // 2
            color = PALETTE[key]
            
            # Shadow effect
            cv2.circle(sidebar, (cx + 2, cy + 2), SWATCH_SIZE // 2, (200, 200, 200), -1)
            # Main color circle
            cv2.circle(sidebar, (cx, cy), SWATCH_SIZE // 2, color, -1)
            # Border
            cv2.circle(sidebar, (cx, cy), SWATCH_SIZE // 2, (150, 150, 150), 2)
            
            # Selected indicator
            if PALETTE[key] == current_color:
                cv2.circle(sidebar, (cx, cy), SWATCH_SIZE // 2 + 5, (108, 92, 231), 4)

        # Draw buttons with modern style
        button_y_start = sidebar_height - button_area_height + BUTTON_MARGIN
        button_colors = {
            "Eraser": (255, 255, 255),
            "Undo": (255, 190, 118),
            "Reset": (255, 118, 117),
            "Save": (85, 239, 196)
        }
        
        for i, name in enumerate(buttons):
            x0 = SWATCH_MARGIN
            y0 = button_y_start + i * (BUTTON_HEIGHT + BUTTON_MARGIN)
            x1 = x0 + sidebar_width - SWATCH_MARGIN * 2
            y1 = y0 + BUTTON_HEIGHT
            
            # Button background with color
            btn_color = button_colors.get(name, (220, 220, 220))
            cv2.rectangle(sidebar, (x0, y0), (x1, y1), btn_color, -1)
            # Border
            cv2.rectangle(sidebar, (x0, y0), (x1, y1), (100, 100, 100), 2)
            # Rounded corners effect
            cv2.circle(sidebar, (x0 + 5, y0 + 5), 5, btn_color, -1)
            cv2.circle(sidebar, (x1 - 5, y0 + 5), 5, btn_color, -1)
            cv2.circle(sidebar, (x0 + 5, y1 - 5), 5, btn_color, -1)
            cv2.circle(sidebar, (x1 - 5, y1 - 5), 5, btn_color, -1)
            
            # Text
            text_color = (50, 50, 50) if name != "Save" else (20, 20, 20)
            cv2.putText(sidebar, name, (x0 + 15, y0 + BUTTON_HEIGHT // 2 + 8),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.65, text_color, 2)

        return np.hstack((sidebar, img))

    # Mouse callback
    def mouse_callback(event, x, y, flags, param):
        nonlocal current_color, scroll_offset, img, history
        
        if event == cv2.EVENT_LBUTTONDOWN:
            if x < sidebar_width:
                start_idx = scroll_offset
                end_idx = min(len(palette_order), scroll_offset + max_visible_swatches)
                
                # Swatches (two columns)
                for i, key in enumerate(palette_order[start_idx:end_idx]):
                    col = i % 2
                    row = i // 2
                    cx = SWATCH_MARGIN + col * (SWATCH_SIZE + SWATCH_MARGIN) + SWATCH_SIZE // 2
                    cy = SWATCH_MARGIN * 2 + row * (SWATCH_SIZE + SWATCH_MARGIN) + SWATCH_SIZE // 2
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
                            # Prompts user for file name
                            root = tk.Tk()
                            root.withdraw()  # Hide the main Tk window
                            file_name = simpledialog.askstring("Save Image", "Enter file name (without extension):")
                            root.destroy()
                            if file_name:
                                # Ensure .png extension
                                if not file_name.lower().endswith(".png"):
                                    file_name += ".png"
                                cv2.imwrite(file_name, img)
                                print(f"✓ Saved as {file_name}")
                        return
            else:
                x_img = x - sidebar_width
                h, w = img.shape[:2]
                if 0 <= x_img < w and 0 <= y < h:
                    history.append(img.copy())
                    if len(history) > 20:  # Limit history
                        history.pop(0)
                    mask = np.zeros((h + 2, w + 2), np.uint8)
                    cv2.floodFill(img, mask, (x_img, y), current_color, (5, 5, 5), (5, 5, 5))

        # Scroll palette
        if event == cv2.EVENT_MOUSEWHEEL:
            if x < sidebar_width:  # Only scroll when mouse is over sidebar
                if flags > 0:
                    scroll_offset = max(0, scroll_offset - 2)
                else:
                    max_scroll = max(0, len(palette_order) - max_visible_swatches)
                    scroll_offset = min(max_scroll, scroll_offset + 2)

    WINDOW_NAME = "Color Magic - Let Your Creativity Flow!"
    cv2.namedWindow(WINDOW_NAME, cv2.WINDOW_NORMAL)
    cv2.setMouseCallback(WINDOW_NAME, mouse_callback)
    
    while True:
        if cv2.getWindowProperty(WINDOW_NAME, cv2.WND_PROP_VISIBLE) < 1:
            break

        display_img = create_display_image()
        cv2.imshow(WINDOW_NAME, display_img)
        key = cv2.waitKey(1) & 0xFF

        # Kept existing 'q' behavior, and added Esc as an extra close option
        if key == ord('q') or key == 27:  # 27 = ESC
            break

    try:
        cv2.destroyWindow(WINDOW_NAME)
    except cv2.error:
        # Window is already gone (user closed it), so just ignore the error
        pass

# Launch
launch_landing_page()