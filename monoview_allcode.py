import functools
import io
import os
import queue
import subprocess
import sys
import threading
from collections import OrderedDict
import tkinter as tk
from tkinter import filedialog
from tkinter import font as tkfont

IS_WIN = sys.platform == "win32"

# --- Windows: crisp rendering on high-DPI screens + proper taskbar identity ---
if IS_WIN:
    import ctypes
    from ctypes import wintypes

    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MonoView.ImageViewer")
    except Exception:
        pass

from PIL import Image, ImageDraw, ImageFile, ImageOps, ImageSequence, ImageTk

Image.MAX_IMAGE_PIXELS = None          # allow very large images
ImageFile.LOAD_TRUNCATED_IMAGES = True  # show partially-corrupt files instead of failing

Resampling = getattr(Image, "Resampling", Image)
Transpose = getattr(Image, "Transpose", Image)

# --- Optional format plugins --------------------------------------------------
HAS_HEIF = False
try:
    import pillow_heif

    pillow_heif.register_heif_opener()
    try:
        pillow_heif.register_avif_opener()
    except Exception:
        pass
    HAS_HEIF = True
except Exception:
    pass

try:
    import pillow_avif  # noqa: F401
except Exception:
    pass

try:
    import rawpy
except Exception:
    rawpy = None

try:
    import cairosvg
except Exception:
    cairosvg = None

try:
    from send2trash import send2trash
except Exception:
    send2trash = None

# --- Supported extensions -----------------------------------------------------
Image.init()
_EXCLUDE = {".pdf", ".eps", ".ps", ".bufr", ".grib", ".h5", ".hdf", ".mpg", ".mpeg",
            ".fits", ".fit", ".fts", ".gbr"}
EXTS = set(Image.registered_extensions()) - _EXCLUDE
EXTS |= {".jfif", ".apng"}
if HAS_HEIF:
    EXTS |= {".heic", ".heif", ".avif"}
RAW_EXTS = {".cr2", ".cr3", ".nef", ".arw", ".dng", ".orf", ".rw2", ".raf", ".pef", ".srw"}
if rawpy:
    EXTS |= RAW_EXTS
if cairosvg:
    EXTS |= {".svg", ".svgz"}

# --- Theme (strictly black & white) ------------------------------------------
BG = "#000000"
PANEL = "#0a0a0a"
LINE = "#262626"
FG = "#ffffff"
DIM = "#8c8c8c"
EDGE = "#3a3a3a"

APP = "MonoView"
MIN_W, MIN_H = 820, 520
MIN_ZOOM, MAX_ZOOM = 0.02, 64.0
MAX_ANIM_FRAMES = 500
CACHE_ITEMS = 5                  # decoded images kept in memory
CACHE_MAX_PIXELS = 60_000_000    # total pixel budget for that cache (~240 MB RGBA)

HELP = [
    ("\u2190  /  \u2192", "Previous / next image"),
    ("Home  /  End", "First / last image"),
    ("Mouse wheel", "Zoom at cursor"),
    ("+  /  \u2212", "Zoom in / out"),
    ("0", "Fit to window"),
    ("1", "Actual size (100%)"),
    ("R  /  Shift+R", "Rotate right / left"),
    ("F11  /  F  /  double-click", "Fullscreen"),
    ("S      [  ]", "Slideshow  /  slower, faster"),
    ("B", "Black / white background"),
    ("Ctrl+O", "Open image(s)"),
    ("Ctrl+D", "Open folder"),
    ("Ctrl+E", "Show file in folder"),
    ("Delete", "Move to Recycle Bin"),
    ("Esc", "Leave fullscreen / close help"),
    ("F1", "This help"),
]

# --- Win32 helpers ------------------------------------------------------------
if IS_WIN:
    user32 = ctypes.windll.user32
    shlwapi = ctypes.windll.shlwapi

    class RECT(ctypes.Structure):
        _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                    ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

    class MONITORINFO(ctypes.Structure):
        _fields_ = [("cbSize", ctypes.c_ulong), ("rcMonitor", RECT),
                    ("rcWork", RECT), ("dwFlags", ctypes.c_ulong)]

    user32.GetParent.argtypes = [wintypes.HWND]
    user32.GetParent.restype = wintypes.HWND
    user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
    user32.MonitorFromWindow.restype = wintypes.HANDLE
    user32.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MONITORINFO)]
    user32.GetMonitorInfoW.restype = wintypes.BOOL
    user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.GetWindowLongW.restype = ctypes.c_long
    user32.SetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_long]
    user32.SetWindowLongW.restype = ctypes.c_long
    shlwapi.StrCmpLogicalW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    shlwapi.StrCmpLogicalW.restype = ctypes.c_int


def _natural_key(path):
    import re
    name = os.path.basename(path).lower()
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", name)]


def sort_paths(paths):
    """Sort like Windows Explorer does (img2 before img10)."""
    if IS_WIN:
        def cmp(a, b):
            return shlwapi.StrCmpLogicalW(os.path.basename(a), os.path.basename(b))
        return sorted(paths, key=functools.cmp_to_key(cmp))
    return sorted(paths, key=_natural_key)


def scan_folder(folder):
    out = []
    try:
        with os.scandir(folder) as it:
            for e in it:
                try:
                    if e.is_file() and os.path.splitext(e.name)[1].lower() in EXTS:
                        out.append(e.path)
                except OSError:
                    continue
    except OSError:
        pass
    return sort_paths(out)


def human_size(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024.0


# --- Image loading ------------------------------------------------------------
def _normalize(im):
    """Convert any PIL mode to something Tk can show (RGB / RGBA)."""
    if im.mode in ("RGB", "RGBA"):
        return im
    if im.mode in ("I;16", "I;16L", "I;16B", "I;16N", "I"):
        try:
            return im.point(lambda v: v * (1 / 256)).convert("L").convert("RGB")
        except Exception:
            pass
    alpha = any(b in ("A", "a") for b in im.getbands()) or "transparency" in im.info
    return im.convert("RGBA" if alpha else "RGB")


def load_image(path):
    ext = os.path.splitext(path)[1].lower()
    fsize = os.path.getsize(path)
    frames, durs = [], []

    if rawpy and ext in RAW_EXTS:
        with rawpy.imread(path) as raw:
            arr = raw.postprocess(use_camera_wb=True)
        frames = [_normalize(Image.fromarray(arr))]
        fmt, mode = "RAW", "RGB"
    elif cairosvg and ext in (".svg", ".svgz"):
        data = cairosvg.svg2png(url=path, scale=2.0)
        im = Image.open(io.BytesIO(data))
        im.load()
        frames = [_normalize(im)]
        fmt, mode = "SVG", im.mode
    else:
        im = Image.open(path)
        fmt, mode = im.format or ext.strip(".").upper(), im.mode
        animated = fmt in ("GIF", "WEBP", "PNG") and getattr(im, "is_animated", False) \
            and getattr(im, "n_frames", 1) > 1
        if animated:
            for i, frame in enumerate(ImageSequence.Iterator(im)):
                if i >= MAX_ANIM_FRAMES:
                    break
                d = frame.info.get("duration", 100) or 100
                frames.append(_normalize(frame.copy().convert("RGBA")))
                durs.append(max(20, int(d)))
        else:
            im.load()
            try:
                im = ImageOps.exif_transpose(im) or im
            except Exception:
                pass
            frames = [_normalize(im)]

    if not durs:
        durs = [100] * len(frames)
    w, h = frames[0].size
    return {"frames": frames, "durs": durs, "format": fmt, "mode": mode,
            "w": w, "h": h, "fsize": fsize}


# --- Small UI widgets ---------------------------------------------------------
class Btn(tk.Label):
    """Flat label-button that inverts (black <-> white) on hover."""

    def __init__(self, master, text, command, font, bg=PANEL, fg=FG,
                 hover_bg=FG, hover_fg=BG, padx=12, pady=6):
        super().__init__(master, text=text, font=font, bg=bg, fg=fg,
                         padx=padx, pady=pady, bd=0, cursor="hand2")
        self._cmd = command
        self._bg, self._fg, self._hbg, self._hfg = bg, fg, hover_bg, hover_fg
        self._hover = False
        self._active = False
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))
        self.bind("<ButtonRelease-1>", self._click)

    def _set_hover(self, v):
        self._hover = v
        self._paint()

    def _click(self, e):
        if 0 <= e.x < self.winfo_width() and 0 <= e.y < self.winfo_height():
            self._cmd()

    def set_active(self, flag):
        self._active = flag
        self._paint()

    def _paint(self):
        inv = self._hover or self._active
        self.config(bg=self._hbg if inv else self._bg, fg=self._hfg if inv else self._fg)


def make_icon():
    s = 256
    im = Image.new("RGBA", (s, s), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((16, 16, s - 16, s - 16), radius=28, outline=(255, 255, 255, 255), width=14)
    d.polygon([(44, 200), (102, 112), (140, 162), (170, 126), (212, 200)], fill=(255, 255, 255, 255))
    d.ellipse((152, 58, 192, 98), fill=(255, 255, 255, 255))
    return im


ICON_FILE = "icon.ico"   # <- put YOUR .ico next to this script with this name


def resource_path(name):
    """Works both when run as a script and when bundled by PyInstaller."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def load_app_icon():
    """Return (ico_path or None, PIL image). Falls back to the built-in icon."""
    p = resource_path(ICON_FILE)
    if os.path.isfile(p):
        try:
            im = Image.open(p)
            im.load()
            return p, im.convert("RGBA")
        except Exception:
            pass
    return None, make_icon()


# --- Main application ---------------------------------------------------------
class Viewer:
    def __init__(self, root, start_paths):
        self.root = root
        root.withdraw()
        root.title(APP)
        root.configure(bg=BG)
        self.scale = root.winfo_fpixels("1i") / 96.0

        # state
        self.files, self.index = [], 0
        self.frames, self.durs, self.fidx, self.cur = [], [], 0, None
        self.zoom, self.ox, self.oy, self.fit_mode = 1.0, 0.0, 0.0, True
        self.fullscreen = self.maximized = False
        self._normal = None
        self._tkimg = self._img_item = None
        self._req = 0
        self._q = queue.Queue()
        self._anim_job = self._slide_job = self._toast_job = self._cfg_job = self._cursor_job = None
        self._slide_on, self._slide_secs = False, 3
        self._msg, self._help_on, self.bg_white = None, False, False
        self._iconified = False
        self._pan = None
        self._meta = {}
        self._last_dir = os.path.expanduser("~")
        self._cache = OrderedDict()          # (path, mtime, size) -> (data, pixel cost)
        self._cache_lock = threading.Lock()
        self._pending = set()
        self._dir = 1                        # last navigation direction (for prefetch)
        self._refine_job = None

        # App icon: taskbar / Alt-Tab / title bar
        ico_path, icon_img = load_app_icon()
        try:
            if ico_path and IS_WIN:
                root.iconbitmap(default=ico_path)      # crisp multi-size taskbar icon
            else:
                self._icon = ImageTk.PhotoImage(icon_img.resize((64, 64), Resampling.LANCZOS))
                root.iconphoto(True, self._icon)
        except Exception:
            pass
        sz = max(16, int(round(18 * self.scale)))
        self._brand_img = ImageTk.PhotoImage(icon_img.resize((sz, sz), Resampling.LANCZOS))

        self._build_fonts()
        self._build_ui()
        self._build_grips()
        self._bind()

        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        w = min(self.d(1200), int(sw * 0.88))
        h = min(self.d(780), int(sh * 0.88))
        root.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")
        root.minsize(self.d(MIN_W), self.d(MIN_H))
        root.overrideredirect(True)          # we draw our own (black) title bar
        root.update_idletasks()
        self._apply_taskbar_style()
        root.deiconify()
        root.after(80, root.focus_force)

        self._poll()
        if start_paths:
            root.after(120, lambda: self.open_paths(start_paths))
        else:
            self._message("Start Here!", "Ctrl+O  \u00b7  Ctrl+D  \u00b7  F1 For Help")

    # ---- helpers ----
    def d(self, n):
        return int(round(n * self.scale))

    def _build_fonts(self):
        fams = set(tkfont.families(self.root))
        ui = "Segoe UI" if "Segoe UI" in fams else "Arial"
        self.icon_fam = "Segoe MDL2 Assets" if "Segoe MDL2 Assets" in fams else None
        self.f_ui = (ui, 9)
        self.f_ui_b = (ui, 9, "bold")
        self.f_brand = (ui, 9, "bold")
        self.f_toast = (ui, 13)
        self.f_big = (ui, 22)
        self.f_sub = (ui, 11)
        self.f_glyph = (self.icon_fam, 9) if self.icon_fam else (ui, 11)

    # ---- UI ----
    def _build_ui(self):
        r, d = self.root, self.d
        self.outer = tk.Frame(r, bg=BG, highlightthickness=1,
                              highlightbackground=EDGE, highlightcolor=EDGE)
        self.outer.pack(fill="both", expand=True)

        # Black custom title bar
        self.titlebar = tk.Frame(self.outer, bg=BG, height=d(36))
        self.titlebar.pack_propagate(False)
        self.brand = tk.Label(self.titlebar, image=self._brand_img, text=" MonoView",
                              compound="left", bg=BG, fg=FG, font=self.f_brand, padx=d(14))
        self.brand.pack(side="left", fill="y")

        g_min, g_max, g_res, g_close = (("\uE921", "\uE922", "\uE923", "\uE8BB") if self.icon_fam
                                        else ("\u2014", "\u2610", "\u2750", "\u2715"))
        self._glyph_max, self._glyph_res = g_max, g_res
        self.btn_close = Btn(self.titlebar, g_close, self.close, self.f_glyph, bg=BG,
                             hover_bg=FG, hover_fg=BG, padx=d(18), pady=0)
        self.btn_max = Btn(self.titlebar, g_max, self.toggle_max, self.f_glyph, bg=BG,
                           hover_bg="#262626", hover_fg=FG, padx=d(18), pady=0)
        self.btn_min = Btn(self.titlebar, g_min, self.minimize, self.f_glyph, bg=BG,
                           hover_bg="#262626", hover_fg=FG, padx=d(18), pady=0)
        for b in (self.btn_close, self.btn_max, self.btn_min):
            b.pack(side="right", fill="y")

        self.title_var = tk.StringVar(value="")
        self.title_lbl = tk.Label(self.titlebar, textvariable=self.title_var, bg=BG,
                                  fg="#d0d0d0", font=self.f_ui)
        self.title_lbl.place(relx=0.5, rely=0.5, anchor="center")

        # Toolbar
        self.toolbar = tk.Frame(self.outer, bg=PANEL, height=d(38))
        self.toolbar.pack_propagate(False)
        tb = self._tb
        tb("Open", self.open_files)
        tb("Folder", self.open_folder)
        self._tb_sep()
        tb("\u25c0", self.prev)
        tb("\u25b6", self.next)
        self._tb_sep()
        tb("\u2212", lambda: self.zoom_by(1 / 1.25))
        tb("+", lambda: self.zoom_by(1.25))
        tb("Fit", self.fit)
        tb("1:1", self.actual_size)
        self._tb_sep()
        tb("\u21ba", lambda: self.rotate(False))
        tb("\u21bb", lambda: self.rotate(True))
        self._tb_sep()
        self.btn_slide = tb("Slideshow", self.toggle_slideshow)
        self.btn_full = tb("Fullscreen", self.toggle_fullscreen)
        self.btn_bg = tb("\u25d0", self.toggle_bg)
        hb = Btn(self.toolbar, "?", self.toggle_help, self.f_ui_b, padx=d(14), pady=d(7))
        hb.pack(side="right", fill="y")

        self.top_sep = tk.Frame(self.outer, bg=LINE, height=1)
        self.bot_sep = tk.Frame(self.outer, bg=LINE, height=1)

        # Status bar
        self.status = tk.Frame(self.outer, bg=PANEL, height=d(26))
        self.status.pack_propagate(False)
        self.status_var = tk.StringVar(value="No images loaded")
        self.zoom_var = tk.StringVar(value="")
        tk.Label(self.status, textvariable=self.status_var, bg=PANEL, fg=DIM, font=self.f_ui,
                 padx=d(12)).pack(side="left")
        tk.Label(self.status, textvariable=self.zoom_var, bg=PANEL, fg=FG, font=self.f_ui_b,
                 padx=d(14)).pack(side="right")

        # Canvas
        self.canvas = tk.Canvas(self.outer, bg=BG, highlightthickness=0, bd=0, cursor="arrow")
        self._layout(True)

    def _tb(self, text, cmd):
        b = Btn(self.toolbar, text, cmd, self.f_ui, padx=self.d(12), pady=self.d(7))
        b.pack(side="left", fill="y")
        return b

    def _tb_sep(self):
        tk.Frame(self.toolbar, bg=LINE, width=1).pack(side="left", fill="y", pady=self.d(9),
                                                       padx=self.d(4))

    def _layout(self, chrome=True):
        for w in (self.titlebar, self.toolbar, self.top_sep, self.bot_sep, self.status, self.canvas):
            w.pack_forget()
        if chrome:
            self.titlebar.pack(side="top", fill="x")
            self.toolbar.pack(side="top", fill="x")
            self.top_sep.pack(side="top", fill="x")
            self.status.pack(side="bottom", fill="x")
            self.bot_sep.pack(side="bottom", fill="x")
        self.canvas.pack(side="top", fill="both", expand=True)

    # ---- resize grips (needed because the native frame is replaced) ----
    def _build_grips(self):
        g, c = self.d(4), self.d(12)
        # Tk's "size_*" cursors exist only on Windows; use X11 names elsewhere
        cur_we, cur_ns, cur_nwse, cur_nesw = (
            ("size_we", "size_ns", "size_nw_se", "size_ne_sw") if IS_WIN else
            ("sb_h_double_arrow", "sb_v_double_arrow", "bottom_right_corner", "bottom_left_corner"))
        spec = {
            "e": dict(relx=1, x=-g, rely=0, relheight=1, width=g, cursor=cur_we),
            "w": dict(relx=0, x=0, rely=0, relheight=1, width=g, cursor=cur_we),
            "s": dict(relx=0, rely=1, y=-g, relwidth=1, height=g, cursor=cur_ns),
            "n": dict(relx=0, rely=0, relwidth=1, height=g, cursor=cur_ns),
            "se": dict(relx=1, x=-c, rely=1, y=-c, width=c, height=c, cursor=cur_nwse),
            "sw": dict(relx=0, rely=1, y=-c, width=c, height=c, cursor=cur_nesw),
            "ne": dict(relx=1, x=-c, rely=0, width=c, height=c, cursor=cur_nesw),
            "nw": dict(relx=0, rely=0, width=c, height=c, cursor=cur_nwse),
        }
        self._grips = {}
        for name in ("e", "w", "s", "n", "se", "sw", "ne", "nw"):
            kw = dict(spec[name])
            cur = kw.pop("cursor")
            f = tk.Frame(self.outer, bg=BG, cursor=cur)
            f.bind("<ButtonPress-1>", lambda e, n=name: self._grip_press(e, n))
            f.bind("<B1-Motion>", self._grip_move)
            self._grips[name] = (f, kw)
        self._show_grips(True)

    def _show_grips(self, show):
        for f, kw in self._grips.values():
            if show:
                f.place(**kw)
                f.lift()
            else:
                f.place_forget()

    def _grip_press(self, e, name):
        r = self.root
        self._rs = (e.x_root, e.y_root, r.winfo_x(), r.winfo_y(), r.winfo_width(),
                    r.winfo_height(), name)

    def _grip_move(self, e):
        mx, my, x, y, w, h, n = self._rs
        dx, dy = e.x_root - mx, e.y_root - my
        mw, mh = self.d(MIN_W), self.d(MIN_H)
        nx, ny, nw, nh = x, y, w, h
        if "e" in n:
            nw = max(mw, w + dx)
        if "s" in n:
            nh = max(mh, h + dy)
        if "w" in n:
            nw = max(mw, w - dx)
            nx = x + (w - nw)
        if "n" in n:
            nh = max(mh, h - dy)
            ny = y + (h - nh)
        self.root.geometry(f"{nw}x{nh}+{nx}+{ny}")

    # ---- bindings ----
    def _bind(self):
        r, c = self.root, self.canvas
        for w in (self.titlebar, self.brand, self.title_lbl):
            w.bind("<ButtonPress-1>", self._drag_start)
            w.bind("<B1-Motion>", self._drag_move)
            w.bind("<Double-Button-1>", lambda e: self.toggle_max())
        c.bind("<Configure>", self._on_cfg)
        c.bind("<ButtonPress-1>", self._on_press)
        c.bind("<B1-Motion>", self._on_drag)
        c.bind("<ButtonRelease-1>", self._on_release)
        c.bind("<Double-Button-1>", lambda e: self.toggle_fullscreen())
        c.bind("<Motion>", self._on_motion)
        r.bind_all("<MouseWheel>", self._on_wheel)
        if not IS_WIN:
            r.bind_all("<Button-4>", self._on_wheel)
            r.bind_all("<Button-5>", self._on_wheel)
        r.bind("<Key>", self._on_key)
        r.bind("<Map>", self._on_map)

    def _on_key(self, e):
        ks = e.keysym
        ctrl, shift = bool(e.state & 0x4), bool(e.state & 0x1)
        if ks == "F4" and (e.state & 0x20000):
            return self.close()
        k = ks.lower() if len(ks) == 1 else ks      # Caps Lock must not change meaning
        if ctrl:
            fn = {"o": self.open_files, "d": self.open_folder, "w": self.close,
                  "e": self.reveal_in_folder}.get(k)
            if fn:
                fn()
            return
        if k == "r":
            return self.rotate(not shift)
        table = {
            "Left": self.prev, "Prior": self.prev, "BackSpace": self.prev,
            "Right": self.next, "Next": self.next, "space": self.next,
            "Home": lambda: self.show(0), "End": lambda: self.show(len(self.files) - 1),
            "plus": lambda: self.zoom_by(1.25), "equal": lambda: self.zoom_by(1.25),
            "KP_Add": lambda: self.zoom_by(1.25),
            "minus": lambda: self.zoom_by(1 / 1.25), "KP_Subtract": lambda: self.zoom_by(1 / 1.25),
            "0": self.fit, "KP_0": self.fit, "1": self.actual_size, "KP_1": self.actual_size,
            "F11": self.toggle_fullscreen, "f": self.toggle_fullscreen,
            "s": self.toggle_slideshow, "b": self.toggle_bg,
            "bracketleft": lambda: self.adjust_speed(+1), "bracketright": lambda: self.adjust_speed(-1),
            "Delete": self.delete_current,
            "F1": self.toggle_help, "question": self.toggle_help,
            "Escape": self._escape,
        }
        fn = table.get(k)
        if fn:
            fn()

    def _escape(self):
        if self._help_on:
            self.toggle_help()
        elif self.fullscreen:
            self.toggle_fullscreen()

    # ---- window management (custom title bar) ----
    def _hwnd(self):
        if not IS_WIN:
            return 0
        wid = self.root.winfo_id()
        return user32.GetParent(wid) or wid

    def _apply_taskbar_style(self):
        """Give the borderless window a taskbar button."""
        if not IS_WIN:
            return
        try:
            hwnd = self._hwnd()
            style = user32.GetWindowLongW(hwnd, -20)           # GWL_EXSTYLE
            style = (style & ~0x00000080) | 0x00040000          # -TOOLWINDOW +APPWINDOW
            user32.SetWindowLongW(hwnd, -20, style)
        except Exception:
            pass

    def minimize(self):
        # overrideredirect windows can't iconify; briefly give the window a frame
        self._iconified = True
        self.root.overrideredirect(False)
        self.root.iconify()

    def _on_map(self, e):
        if e.widget is self.root and self._iconified:
            self._iconified = False
            self.root.after(30, self._restore_chrome)

    def _restore_chrome(self):
        self.root.overrideredirect(True)
        self._apply_taskbar_style()
        self.root.withdraw()
        self.root.after(15, lambda: (self.root.deiconify(), self.root.focus_force()))

    def _monitor(self):
        """((x,y,w,h) work area, (x,y,w,h) full monitor) for the window's monitor."""
        if IS_WIN:
            try:
                hmon = user32.MonitorFromWindow(self._hwnd(), 2)
                mi = MONITORINFO()
                mi.cbSize = ctypes.sizeof(mi)
                if user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
                    w, m = mi.rcWork, mi.rcMonitor
                    return ((w.left, w.top, w.right - w.left, w.bottom - w.top),
                            (m.left, m.top, m.right - m.left, m.bottom - m.top))
            except Exception:
                pass
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        return (0, 0, sw, sh), (0, 0, sw, sh)

    def _cur_geo(self):
        r = self.root
        return (r.winfo_width(), r.winfo_height(), r.winfo_x(), r.winfo_y())

    def toggle_max(self):
        if self.fullscreen:
            return
        if self.maximized:
            self.maximized = False
            w, h, x, y = self._normal
            self.root.geometry(f"{w}x{h}+{x}+{y}")
            self.btn_max.config(text=self._glyph_max)
            self._show_grips(True)
        else:
            self._normal = self._cur_geo()
            (x, y, w, h), _ = self._monitor()
            self.root.geometry(f"{w}x{h}+{x}+{y}")
            self.maximized = True
            self.btn_max.config(text=self._glyph_res)
            self._show_grips(False)

    def _drag_start(self, e):
        self.root.focus_force()
        self._dx = e.x_root - self.root.winfo_x()
        self._dy = e.y_root - self.root.winfo_y()

    def _drag_move(self, e):
        if self.fullscreen:
            return
        if self.maximized:   # drag out of maximized -> restore under the cursor
            w0 = max(1, self.root.winfo_width())
            frac = (e.x_root - self.root.winfo_x()) / w0
            nw, nh, _, _ = self._normal
            self.maximized = False
            self.btn_max.config(text=self._glyph_max)
            self._show_grips(True)
            self._dx = int(nw * frac)
            self.root.geometry(f"{nw}x{nh}+{e.x_root - self._dx}+{e.y_root - self._dy}")
            return
        self.root.geometry(f"+{e.x_root - self._dx}+{e.y_root - self._dy}")

    def toggle_fullscreen(self):
        if self.fullscreen:
            self.fullscreen = False
            self._layout(True)
            self.outer.config(highlightthickness=1)
            self.canvas.config(cursor="arrow")
            self.btn_full.set_active(False)
            if self.maximized:
                (x, y, w, h), _ = self._monitor()
                self.root.geometry(f"{w}x{h}+{x}+{y}")
            else:
                w, h, x, y = self._normal
                self.root.geometry(f"{w}x{h}+{x}+{y}")
                self._show_grips(True)
        else:
            if not self.maximized:
                self._normal = self._cur_geo()
            _, (x, y, w, h) = self._monitor()
            self.fullscreen = True
            self._show_grips(False)
            self._layout(False)
            self.outer.config(highlightthickness=0)
            self.root.geometry(f"{w}x{h}+{x}+{y}")
            self.btn_full.set_active(True)
            self._schedule_cursor_hide()
            self.root.after(150, lambda: self.toast("Esc to exit fullscreen", 1400))
        self.canvas.focus_set()

    def _schedule_cursor_hide(self):
        if self._cursor_job:
            self.root.after_cancel(self._cursor_job)
        self._cursor_job = self.root.after(1600, self._hide_cursor)

    def _hide_cursor(self):
        self._cursor_job = None
        if self.fullscreen and not self._pan:
            self.canvas.config(cursor="none")

    def _on_motion(self, e):
        if self.fullscreen:
            self.canvas.config(cursor="arrow")
            self._schedule_cursor_hide()

    def close(self):
        self.root.destroy()

    # ---- opening files ----
    def open_files(self):
        pats = " ".join("*" + x for x in sorted(EXTS))
        paths = filedialog.askopenfilenames(
            parent=self.root, title="Open image(s)", initialdir=self._last_dir,
            filetypes=[("Images", pats), ("All files", "*.*")])
        if paths:
            self.open_paths([os.path.normpath(p) for p in paths])

    def open_folder(self):
        folder = filedialog.askdirectory(parent=self.root, title="Select a folder of images",
                                         initialdir=self._last_dir, mustexist=True)
        if folder:
            self.open_paths([os.path.normpath(folder)])

    def open_paths(self, paths):
        paths = [os.path.abspath(p) for p in paths if os.path.exists(p)]
        if not paths:
            return
        start = 0
        if len(paths) == 1 and os.path.isdir(paths[0]):
            files = scan_folder(paths[0])
            self._last_dir = paths[0]
            if not files:
                self._set_empty("No images found in this folder", paths[0])
                return
        elif len(paths) == 1:
            p = paths[0]
            folder = os.path.dirname(p)
            self._last_dir = folder
            files = scan_folder(folder)
            if os.path.normcase(p) not in [os.path.normcase(f) for f in files]:
                files = sort_paths(files + [p])
            start = [os.path.normcase(f) for f in files].index(os.path.normcase(p))
        else:
            files = []
            for p in paths:
                files += scan_folder(p) if os.path.isdir(p) else [p]
            files = sort_paths(list(dict.fromkeys(files)))
            first = paths[0]
            self._last_dir = first if os.path.isdir(first) else os.path.dirname(first)
            if not files:
                self._set_empty("No images found", "")
                return
        self.files = files
        self.show(start)

    def _set_empty(self, title, sub):
        self.files, self.cur, self.frames, self._meta = [], None, [], {}
        self._stop_anim()
        self.title_var.set("")
        self.zoom_var.set("")
        self.status_var.set("No images loaded")
        self._message(title, sub)

    # ---- navigation ----
    def show(self, idx):
        if not self.files:
            return
        self.index = max(0, min(len(self.files) - 1, idx))
        path = self.files[self.index]
        self._stop_anim()
        self._reset_slide_timer()
        name = os.path.basename(path)
        self.title_var.set(self._shorten(f"{name}   \u00b7   {self.index + 1} / {len(self.files)}"))
        self.root.title(f"{name} - {APP}")
        self._req += 1
        rid = self._req
        key = self._cache_key(path)
        hit = self._cache_get(key)
        if hit is not None:                      # already decoded -> instant
            self._q.put((rid, ("ok", hit)))
            return
        self.status_var.set("Loading\u2026")

        def work():
            try:
                data = load_image(path)
                self._cache_put(key, data)
                res = ("ok", data)
            except Exception as ex:   # noqa: BLE001
                res = ("err", f"{type(ex).__name__}: {ex}")
            self._q.put((rid, res))

        threading.Thread(target=work, daemon=True).start()

    # ---- decoded-image cache + prefetch ----
    @staticmethod
    def _cache_key(path):
        try:
            st = os.stat(path)
            return (path, st.st_mtime_ns, st.st_size)
        except OSError:
            return None

    def _cache_get(self, key):
        if key is None:
            return None
        with self._cache_lock:
            item = self._cache.get(key)
            if item is None:
                return None
            self._cache.move_to_end(key)
            return item[0]

    def _cache_put(self, key, data):
        if key is None:
            return
        cost = data["w"] * data["h"] * len(data["frames"])
        if cost > CACHE_MAX_PIXELS // 2:
            return
        with self._cache_lock:
            self._cache[key] = (data, cost)
            self._cache.move_to_end(key)
            total = sum(c for _, c in self._cache.values())
            while self._cache and (len(self._cache) > CACHE_ITEMS or total > CACHE_MAX_PIXELS):
                _, (_, c) = self._cache.popitem(last=False)
                total -= c

    def _prefetch_next(self):
        """Decode the neighbour in the direction of travel while the user looks at this one."""
        n = len(self.files)
        if n < 2:
            return
        path = self.files[(self.index + self._dir) % n]
        key = self._cache_key(path)
        if key is None or key[2] > 60 * 1024 * 1024:
            return
        with self._cache_lock:
            if key in self._cache or key in self._pending:
                return
            self._pending.add(key)

        def work():
            try:
                self._cache_put(key, load_image(path))
            except Exception:   # noqa: BLE001
                pass
            finally:
                with self._cache_lock:
                    self._pending.discard(key)

        threading.Thread(target=work, daemon=True).start()

    @staticmethod
    def _shorten(s, n=90):
        return s if len(s) <= n else s[: n - 1] + "\u2026"

    def next(self):
        if self.files:
            self._dir = 1
            self.show((self.index + 1) % len(self.files))

    def prev(self):
        if self.files:
            self._dir = -1
            self.show((self.index - 1) % len(self.files))

    def _poll(self):
        try:
            while True:
                rid, res = self._q.get_nowait()
                if rid == self._req:
                    self._on_loaded(res)
        except queue.Empty:
            pass
        self.root.after(15, self._poll)

    def _on_loaded(self, res):
        kind, data = res
        self._msg = None
        if kind == "err":
            self.cur, self.frames = None, []
            self._meta = {}
            self.zoom_var.set("")
            self.status_var.set(f"{self.index + 1} / {len(self.files)}   \u00b7   Can't open this file")
            self._message("Can't open this image", os.path.basename(self.files[self.index]) +
                          "\n" + data)
            return
        self.frames, self.durs, self.fidx = data["frames"], data["durs"], 0
        self.cur = self.frames[0]
        self._meta = data
        self._clear_canvas()
        self.fit()
        self._update_status()
        if len(self.frames) > 1:
            self._anim_job = self.root.after(self.durs[0], self._animate)
        if self._help_on:
            self._draw_help()
        if self.fullscreen:
            self.toast(os.path.basename(self.files[self.index]) +
                       f"   ({self.index + 1}/{len(self.files)})", 1500)
        self._prefetch_next()

    def _update_status(self):
        m = self._meta
        if not m:
            return
        parts = [f"{self.index + 1} / {len(self.files)}", f"{m['w']} \u00d7 {m['h']}",
                 f"{m['format']} \u00b7 {m['mode']}", human_size(m["fsize"])]
        if len(self.frames) > 1:
            parts.append(f"{len(self.frames)} frames")
        if self._slide_on:
            parts.append(f"Slideshow {self._slide_secs}s")
        self.status_var.set("   \u00b7   ".join(parts))

    # ---- animation ----
    def _animate(self):
        self._anim_job = None
        if len(self.frames) < 2:
            return
        self.fidx = (self.fidx + 1) % len(self.frames)
        self.cur = self.frames[self.fidx]
        self._render()
        self._anim_job = self.root.after(self.durs[self.fidx], self._animate)

    def _stop_anim(self):
        if self._anim_job:
            self.root.after_cancel(self._anim_job)
            self._anim_job = None

    # ---- rendering ----
    def _clear_canvas(self):
        self.canvas.delete("all")
        self._img_item = None

    def _render(self, fast=False):
        c = self.canvas
        if self.cur is None:
            return
        cw, ch = c.winfo_width(), c.winfo_height()
        if cw < 4 or ch < 4:
            return
        W, H = self.cur.size
        z = self.zoom
        iw, ih = W * z, H * z
        self.ox = (cw - iw) / 2 if iw <= cw else min(0.0, max(cw - iw, self.ox))
        self.oy = (ch - ih) / 2 if ih <= ch else min(0.0, max(ch - ih, self.oy))

        # Only the visible part of the image is resampled -> fast at any zoom level
        sx0, sy0 = max(0.0, -self.ox / z), max(0.0, -self.oy / z)
        sx1, sy1 = min(float(W), (cw - self.ox) / z), min(float(H), (ch - self.oy) / z)
        if sx1 - sx0 <= 0 or sy1 - sy0 <= 0:
            return
        dw, dh = max(1, int(round((sx1 - sx0) * z))), max(1, int(round((sy1 - sy0) * z)))
        if fast:
            rs = Resampling.NEAREST if z > 1 else Resampling.BILINEAR
        elif z >= 8:
            rs = Resampling.NEAREST
        elif z > 1:
            rs = Resampling.BICUBIC
        elif W * H <= 16_000_000:
            rs = Resampling.LANCZOS
        else:
            rs = Resampling.BILINEAR
        view = self.cur.resize((dw, dh), rs, box=(sx0, sy0, sx1, sy1),
                               reducing_gap=2.0 if z < 1 else None)
        x, y = int(round(self.ox + sx0 * z)), int(round(self.oy + sy0 * z))
        self._tkimg = ImageTk.PhotoImage(view)
        if self._img_item is None:
            self._img_item = c.create_image(x, y, anchor="nw", image=self._tkimg, tags="img")
            c.tag_lower("img")
        else:
            c.itemconfig(self._img_item, image=self._tkimg)
            c.coords(self._img_item, x, y)
        self.zoom_var.set(f"{round(z * 100)}%")

    def _render_fast(self):
        """Cheap resample while dragging/zooming; crisp re-render after a short pause."""
        self._render(fast=True)
        if self._refine_job:
            self.root.after_cancel(self._refine_job)
        self._refine_job = self.root.after(140, self._refine)

    def _refine(self):
        self._refine_job = None
        if self.cur is not None:
            self._render()

    def fit(self):
        if self.cur is None:
            return
        cw, ch = max(1, self.canvas.winfo_width()), max(1, self.canvas.winfo_height())
        W, H = self.cur.size
        self.zoom = min(cw / W, ch / H, 1.0)
        self.fit_mode = True
        self.ox = self.oy = 0.0
        self._render()

    def actual_size(self):
        if self.cur is not None:
            self.zoom_by(1.0 / self.zoom)

    def zoom_by(self, factor, px=None, py=None, fast=False):
        if self.cur is None:
            return
        new = max(MIN_ZOOM, min(MAX_ZOOM, self.zoom * factor))
        if abs(new - self.zoom) < 1e-9:
            return
        cw, ch = self.canvas.winfo_width(), self.canvas.winfo_height()
        if px is None:
            px, py = cw / 2, ch / 2
        r = new / self.zoom
        self.ox = px - (px - self.ox) * r
        self.oy = py - (py - self.oy) * r
        self.zoom = new
        self.fit_mode = False
        self._render_fast() if fast else self._render()
        self.toast(f"{round(new * 100)}%", 700)

    def rotate(self, clockwise=True):
        if not self.frames:
            return
        op = Transpose.ROTATE_270 if clockwise else Transpose.ROTATE_90
        self.frames = [f.transpose(op) for f in self.frames]
        self.cur = self.frames[self.fidx]
        self._meta = dict(self._meta, w=self.cur.size[0], h=self.cur.size[1])
        self._update_status()
        self.fit()

    # ---- mouse ----
    def _on_press(self, e):
        self.canvas.focus_set()
        self._pan = (e.x, e.y, self.ox, self.oy)
        self.canvas.config(cursor="fleur")

    def _on_drag(self, e):
        if self._pan and self.cur is not None:
            x0, y0, ox0, oy0 = self._pan
            self.ox, self.oy = ox0 + e.x - x0, oy0 + e.y - y0
            self._render_fast()

    def _on_release(self, e):
        self._pan = None
        self.canvas.config(cursor="arrow")
        if self.fullscreen:
            self._schedule_cursor_hide()

    def _on_wheel(self, e):
        c = self.canvas
        px, py = e.x_root - c.winfo_rootx(), e.y_root - c.winfo_rooty()
        if 0 <= px < c.winfo_width() and 0 <= py < c.winfo_height():
            if e.num == 4:                      # X11 wheel up
                steps = 1.0
            elif e.num == 5:                    # X11 wheel down
                steps = -1.0
            elif abs(e.delta) >= 120:           # Windows
                steps = e.delta / 120.0
            else:                               # macOS (small deltas)
                steps = float(e.delta)
            if steps:
                self.zoom_by(1.18 ** steps, px, py, fast=True)

    def _on_cfg(self, e):
        if self._cfg_job:
            self.root.after_cancel(self._cfg_job)
        self._cfg_job = self.root.after(12, self._after_cfg)

    def _after_cfg(self):
        self._cfg_job = None
        if self.cur is not None:
            if self.fit_mode:
                self.fit()
            else:
                self._render()
        else:
            self._redraw_message()
        if self._help_on:
            self._draw_help()

    # ---- overlays ----
    def _fg(self):
        return BG if self.bg_white else FG

    def _dim(self):
        return "#555555" if self.bg_white else DIM

    def _message(self, title, sub=""):
        self._msg = (title, sub)
        self._redraw_message()

    def _redraw_message(self):
        c = self.canvas
        if self._msg is None and not self.files:
            self._msg = ("Start Here!", "Ctrl+O  \u00b7  Ctrl+D  \u00b7  F1 For Help")
        if self._msg is None:
            return
        self._clear_canvas()
        cw, ch = max(1, c.winfo_width()), max(1, c.winfo_height())
        title, sub = self._msg
        c.create_text(cw / 2, ch / 2 - self.d(14), text=title, fill=self._fg(), font=self.f_big,
                      justify="center", width=cw - self.d(80))
        if sub:
            c.create_text(cw / 2, ch / 2 + self.d(5), text=sub, fill=self._dim(), font=self.f_sub,
                          justify="center", width=cw - self.d(80), anchor="n")
        if self._help_on:
            self._draw_help()

    def toast(self, text, ms=1100):
        c = self.canvas
        c.delete("toast")
        if self._toast_job:
            self.root.after_cancel(self._toast_job)
        cw = c.winfo_width()
        t = c.create_text(cw // 2, self.d(34), text=text, fill=FG, font=self.f_toast, tags="toast")
        x0, y0, x1, y1 = c.bbox(t)
        px, py = self.d(16), self.d(8)
        r = c.create_rectangle(x0 - px, y0 - py, x1 + px, y1 + py, fill=BG, outline="#4a4a4a",
                               tags="toast")
        c.tag_lower(r, t)
        self._toast_job = self.root.after(ms, lambda: c.delete("toast"))

    def toggle_help(self):
        self._help_on = not self._help_on
        if self._help_on:
            self._draw_help()
        else:
            self.canvas.delete("help")

    def _draw_help(self):
        c = self.canvas
        c.delete("help")
        cw, ch = c.winfo_width(), c.winfo_height()
        lh = max(self.d(16), min(self.d(25), (ch - self.d(110)) / (len(HELP) + 3)))
        top = ch / 2 - len(HELP) * lh / 2 + lh
        cx = cw / 2
        first = c.create_text(cx, top - lh * 1.7, text="K E Y B O A R D   &   M O U S E", fill=FG,
                              font=self.f_ui_b, tags="help")
        for i, (k, desc) in enumerate(HELP):
            y = top + i * lh
            c.create_text(cx - self.d(14), y, text=k, anchor="e", fill=FG, font=self.f_ui_b, tags="help")
            c.create_text(cx + self.d(14), y, text=desc, anchor="w", fill="#b0b0b0", font=self.f_ui,
                          tags="help")
        x0, y0, x1, y1 = c.bbox("help")
        pad = self.d(26)
        r = c.create_rectangle(x0 - pad, y0 - pad, x1 + pad, y1 + pad, fill=BG, outline="#4a4a4a",
                               tags="help")
        c.tag_lower(r, first)

    # ---- file actions ----
    def delete_current(self):
        if not self.files:
            return
        path = self.files[self.index]
        name = os.path.basename(path)
        if send2trash is None:
            self.toast("Delete needs send2trash   (pip install send2trash)", 2400)
            return
        try:
            send2trash(os.path.abspath(path))
        except Exception as ex:   # noqa: BLE001
            self.toast(f"Couldn't delete: {ex}", 2400)
            return
        del self.files[self.index]
        if not self.files:
            self._set_empty("No more images", "")
            return
        self.show(min(self.index, len(self.files) - 1))
        self.toast(f"Moved to Recycle Bin: {name}", 1800)

    def reveal_in_folder(self):
        if not self.files:
            return
        path = os.path.abspath(self.files[self.index])
        try:
            if IS_WIN:
                subprocess.Popen(f'explorer /select,"{path}"')
            elif sys.platform == "darwin":
                subprocess.Popen(["open", "-R", path])
            else:
                subprocess.Popen(["xdg-open", os.path.dirname(path)])
        except Exception as ex:   # noqa: BLE001
            self.toast(f"Couldn't open folder: {ex}", 2000)

    # ---- slideshow / background ----
    def toggle_slideshow(self):
        if len(self.files) < 2:
            self.toast("Open two or more images to start a slideshow", 1500)
            return
        self._slide_on = not self._slide_on
        self.btn_slide.set_active(self._slide_on)
        self._reset_slide_timer()
        self._update_status()
        self.toast(f"Slideshow {'on' if self._slide_on else 'off'}  ({self._slide_secs}s)", 1000)

    def adjust_speed(self, delta):
        self._slide_secs = max(1, min(30, self._slide_secs + delta))
        self._reset_slide_timer()
        self._update_status()
        self.toast(f"Slide interval: {self._slide_secs}s", 900)

    def _reset_slide_timer(self):
        if self._slide_job:
            self.root.after_cancel(self._slide_job)
            self._slide_job = None
        if self._slide_on:
            self._slide_job = self.root.after(int(self._slide_secs * 1000), self._slide_tick)

    def _slide_tick(self):
        self._slide_job = None
        self.next()

    def toggle_bg(self):
        self.bg_white = not self.bg_white
        self.canvas.config(bg=FG if self.bg_white else BG)
        self.btn_bg.set_active(self.bg_white)
        if self.cur is None:
            self._redraw_message()


def main():
    if "--make-icon" in sys.argv:
        make_icon().save("icon.ico", sizes=[(256, 256), (128, 128), (64, 64),
                                                (48, 48), (32, 32), (16, 16)])
        print("Wrote icon.ico")
        return
    paths = [a for a in sys.argv[1:] if not a.startswith("--")]
    root = tk.Tk()
    Viewer(root, paths)
    root.mainloop()


if __name__ == "__main__":
    main()