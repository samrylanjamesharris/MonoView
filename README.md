<p align="center">
  <img src="icon.ico" alt="MonoView Icon" width="120" height="120">
</p>

<h1 align="center">MonoView</h1>

<p align="center">
  A fast, minimalist, strictly black-and-white image viewer for Windows.
</p>

<p align="center">
  <a href="https://github.com/samrylanjamesharris/MonoView/releases/tag/1.0">
    <img src="https://img.shields.io/badge/Download-MonoView.exe-000000?style=for-the-badge&logo=windows&logoColor=white" alt="Download EXE">
  </a>
  <img src="https://img.shields.io/badge/Platform-Windows-000000?style=for-the-badge" alt="Platform">
  <img src="https://img.shields.io/badge/Python-Tkinter-000000?style=for-the-badge" alt="Python Tkinter">
</p>

---

## Overview

**MonoView** is a lightweight desktop image viewer designed for distraction-free viewing. It features a custom borderless black-and-white UI, crisp high-DPI rendering, smooth cursor-anchored zooming, and background prefetching so browsing large folders feels instant.

## Download

1. Go to the [**Releases**](../../releases) page.
2. Download the latest `MonoView Installer.exe`.
3. Go through the install, and that's it.

> **Tip:** You can pass an image or folder path directly to `MonoView.exe` (or set it as your default app for image files)[cite: 2].

## Features

* **Strictly Monochrome UI:** Custom frameless black-and-white interface with hover-inverting controls and edge resize grips[cite: 2].
* **Instant Navigation:** Multi-threaded image loading with an in-memory LRU cache (`5` images / `60 MP` budget) and automatic neighbor prefetching[cite: 2].
* **Smooth Zoom & Pan:** Only the visible region of the image is resampled during rendering, keeping zooming (`2%`–`6400%`) fast at any resolution[cite: 2].
* **Animated Image Support:** Plays animated `GIF`, `WEBP`, and `APNG`/`PNG` files (up to 500 frames)[cite: 2].
* **Wide Format Compatibility:**
  * Standard formats via Pillow (`.jpg`, `.png`, `.bmp`, `.webp`, `.gif`, `.tiff`, `.jfif`, `.apng`, etc.)[cite: 2]
  * Optional plugin support for **HEIF/AVIF** (`pillow-heif` / `pillow-avif`), **Camera RAW** (`.cr2`, `.cr3`, `.nef`, `.arw`, `.dng`, `.orf`, `.rw2`, `.raf`, `.pef`, `.srw` via `rawpy`), and **SVG** (`cairosvg`)[cite: 2]
* **Windows Explorer Sorting:** Natural numeric sorting (`img2` before `img10`) matching Windows Explorer[cite: 2].
* **Built-in Slideshow:** Adjustable interval from `1s` to `30s`[cite: 2].
* **Toggleable Background:** Switch between pure black and pure white canvas backgrounds for inspecting transparent images[cite: 2].
* **Safe File Management:** Move images to the Recycle Bin (`send2trash`) or reveal them directly in File Explorer[cite: 2].
* **High-DPI & Large Image Ready:** Crisp DPI-aware rendering on Windows, automatic EXIF orientation correction, and no artificial max-pixel limit[cite: 2].

## Keyboard & Mouse Shortcuts

| Key / Action | Description |
| :--- | :--- |
| `←` / `→` (or `Space` / `Backspace`) | Previous / next image[cite: 2] |
| `Home` / `End` | First / last image[cite: 2] |
| `Mouse wheel` | Zoom at cursor[cite: 2] |
| `+` / `−` | Zoom in / out[cite: 2] |
| `0` | Fit to window[cite: 2] |
| `1` | Actual size (`100%`)[cite: 2] |
| `R` / `Shift+R` | Rotate right / left[cite: 2] |
| `F11` / `F` / `Double-click` | Toggle fullscreen[cite: 2] |
| `S` | Toggle slideshow[cite: 2] |
| `[` / `]` | Slideshow slower / faster (`1s`–`30s`)[cite: 2] |
| `B` | Toggle black / white background[cite: 2] |
| `Ctrl+O` | Open image(s)[cite: 2] |
| `Ctrl+D` | Open folder[cite: 2] |
| `Ctrl+E` | Show file in folder[cite: 2] |
| `Delete` | Move to Recycle Bin[cite: 2] |
| `Esc` | Leave fullscreen / close help[cite: 2] |
| `F1` / `?` | Show / hide shortcuts overlay[cite: 2] |

## Running from Source

If you want to run or modify `mono_image_viewer.py` directly[cite: 2]:

### Requirements
* Python 3.8+
* `Pillow` (required)[cite: 2]
* Optional packages for extra features:
  ```bash
  pip install pillow send2trash pillow-heif rawpy cairosvg
