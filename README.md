# Color Magic – Interactive Coloring Book

An interactive Tkinter desktop app for coloring line art with responsive UI, smart preprocessing, undo/redo, custom palettes, and high‑fidelity outline preservation.

## Prerequisites
- Python 3.9+ (3.11 recommended)
- pip (ships with Python)
- Tkinter (bundled with standard Python installers on Windows/macOS; on some Linux distros install `python3-tk`)

## Installation
```bash
cd "Semester Project"
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## Images
Place source drawings inside `images/` as `.png`, `.jpg`, or `.jpeg`. The landing page lists every readable file in that folder. Invalid images are skipped with a console warning.

## Running the App
```bash
python colorbyNumber.py
```

### Controls
- **Landing page:** click any thumbnail to launch the coloring canvas (F11 toggles fullscreen, Esc exits fullscreen).
- **Coloring canvas:**
  - Click a swatch to select it; the “Current Color” bar updates immediately.
  - Click inside a region to flood‑fill it. Outlines are preserved automatically.
  - Buttons: `Eraser` (fills with white), `Undo`, `Reset`, `Save` (prompts for filename).
  - Status messages appear beneath the canvas for 2 seconds.

## Saving Artwork
Press **Save** → choose location/name in the file dialog → image is written using OpenCV (`.png` by default, `.jpg` also supported). Cancelling shows an informational toast in the status area.

## Troubleshooting
- **App crashes on launch:** ensure every file in `images/` is a valid bitmap; unreadable files are logged but skipped, so delete/replace corrupted images.
- **Tkinter missing:** install OS package (e.g., `sudo apt install python3-tk` on Ubuntu).
- **Flood fill leaves speckles:** click Reset to re-run preprocessing—outline preservation only affects the lines, so interior speckles usually originate from the source art; consider cleaning the image beforehand.

## Project Structure
```
Semester Project/
├─ colorbyNumber.py   # main application
├─ images/            # sample drawings (add your own here)
└─ requirements.txt   # Python dependencies
```

Feel free to customize the palette, UI text, or preprocessing stages directly in `colorbyNumber.py`. Contributions are welcome! 

