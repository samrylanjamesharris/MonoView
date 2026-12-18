<!DOCTYPE html>
<html lang="en" class="scroll-smooth">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>MonoView — Monochrome Image Viewer for Windows</title>
  <meta name="description" content="A strictly monochrome, distraction-free Windows desktop image viewer." />
  <script src="https://cdn.tailwindcss.com"></script>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet" />
  <script>
    tailwind.config = {
      theme: {
        extend: {
          colors: {
            monoBg: '#000000',
            monoPanel: '#0a0a0a',
            monoLine: '#262626',
            monoEdge: '#3a3a3a',
            monoFg: '#ffffff',
            monoDim: '#8c8c8c',
          },
          fontFamily: {
            sans: ['Inter', 'Segoe UI', 'system-ui', 'sans-serif'],
            mono: ['JetBrains Mono', 'ui-monospace', 'SFMono-Regular', 'monospace'],
          },
        },
      },
    };
  </script>
  <style>
    /* Strict monochrome base & zero-shadow flat UI */
    html, body {
      background-color: #000000;
      color: #ffffff;
      font-family: 'Inter', 'Segoe UI', system-ui, sans-serif;
      -webkit-font-smoothing: antialiased;
    }

    /* Flat hover inversion button matching MonoView's custom Btn widget */
    .btn-invert {
      transition: background-color 120ms linear, color 120ms linear, border-color 120ms linear;
    }
    .btn-invert:hover {
      background-color: #ffffff;
      color: #000000;
      border-color: #ffffff;
    }
    .btn-invert-solid {
      background-color: #ffffff;
      color: #000000;
      border: 1px solid #ffffff;
      transition: background-color 120ms linear, color 120ms linear;
    }
    .btn-invert-solid:hover {
      background-color: #000000;
      color: #ffffff;
    }

    /* Subtle toolbar button inside mockup */
    .tb-btn {
      transition: background-color 100ms linear, color 100ms linear;
      user-select: none;
    }
    .tb-btn:hover,
    .tb-btn.active {
      background-color: #ffffff;
      color: #000000;
    }

    /* Smooth transform for interactive mockup image */
    #mockup-art {
      transition: transform 160ms ease-out;
      transform-origin: center center;
    }
    #mockup-canvas {
      transition: background-color 140ms linear;
    }

    /* Custom subtle scrollbar */
    ::-webkit-scrollbar {
      width: 8px;
      height: 8px;
    }
    ::-webkit-scrollbar-track {
      background: #000000;
    }
    ::-webkit-scrollbar-thumb {
      background: #262626;
    }
    ::-webkit-scrollbar-thumb:hover {
      background: #3a3a3a;
    }
  </style>
</head>
<body class="bg-monoBg text-monoFg min-h-screen flex flex-col">

  <!-- Reusable SVG Logo Symbol (matches icon.ico: white 8-pointed bold asterisk inside black square) -->
  <svg xmlns="http://www.w3.org/2000/svg" class="hidden">
    <symbol id="monoview-logo" viewBox="0 0 64 64">
      <rect x="0" y="0" width="64" height="64" fill="#000000" />
      <rect x="1" y="1" width="62" height="62" fill="none" stroke="#3a3a3a" stroke-width="2" />
      <!-- 8-pointed bold asterisk -->
      <g fill="#ffffff" transform="translate(32 32)">
        <rect x="-4.5" y="-21" width="9" height="42" />
        <rect x="-4.5" y="-21" width="9" height="42" transform="rotate(45)" />
        <rect x="-4.5" y="-21" width="9" height="42" transform="rotate(90)" />
        <rect x="-4.5" y="-21" width="9" height="42" transform="rotate(135)" />
      </g>
    </symbol>
  </svg>

  <!-- 1. Header / Navbar -->
  <header class="sticky top-0 z-50 bg-monoBg/95 backdrop-blur border-b border-monoLine">
    <div class="max-w-6xl mx-auto px-4 sm:px-6 h-14 flex items-center justify-between">
      <a href="#" class="flex items-center gap-3 group">
        <svg class="w-6 h-6 shrink-0" aria-hidden="true">
          <use href="#monoview-logo"></use>
        </svg>
        <span class="font-semibold tracking-tight text-sm sm:text-base">MonoView</span>
      </a>

      <nav class="hidden md:flex items-center gap-6 text-sm text-monoDim">
        <a href="#features" class="hover:text-monoFg transition-colors">Features</a>
        <a href="#shortcuts" class="hover:text-monoFg transition-colors">Shortcuts</a>
        <a href="#formats" class="hover:text-monoFg transition-colors">Formats</a>
        <a href="#download" class="hover:text-monoFg transition-colors">Download</a>
      </nav>

      <div class="flex items-center gap-2">
        <a href="https://github.com/yourusername/monoview" target="_blank" rel="noopener noreferrer"
           class="btn-invert border border-monoEdge px-3 py-1.5 text-xs font-mono uppercase tracking-wider">
          GitHub
        </a>
      </div>
    </div>
  </header>

  <main class="flex-1">

    <!-- 2. Hero Section -->
    <section class="max-w-6xl mx-auto px-4 sm:px-6 pt-16 sm:pt-24 pb-16 sm:pb-24">
      <div class="max-w-3xl mx-auto text-center">
        <div class="inline-flex items-center gap-2 border border-monoLine bg-monoPanel px-3 py-1 mb-6 text-xs font-mono text-monoDim">
          <span>WINDOWS DESKTOP</span>
          <span class="text-monoEdge">/</span>
          <span>PORTABLE .EXE</span>
        </div>

        <h1 class="text-4xl sm:text-6xl font-bold tracking-tight text-monoFg mb-5">
          MonoView
        </h1>

        <p class="text-base sm:text-xl text-monoDim max-w-2xl mx-auto mb-9 leading-relaxed">
          A strictly monochrome, distraction-free image viewer for Windows.
        </p>

        <div class="flex flex-col sm:flex-row items-center justify-center gap-3 mb-14 sm:mb-16">
          <a href="#download"
             class="btn-invert-solid w-full sm:w-auto px-6 py-3 text-sm font-medium inline-flex items-center justify-center gap-2">
            <span>Download MonoView.exe</span>
            <span class="font-mono text-xs">↓</span>
          </a>
          <a href="https://github.com/yourusername/monoview" target="_blank" rel="noopener noreferrer"
             class="btn-invert w-full sm:w-auto border border-monoEdge bg-monoBg text-monoFg px-6 py-3 text-sm font-medium inline-flex items-center justify-center gap-2">
            <span>View on GitHub</span>
            <span class="font-mono text-xs">↗</span>
          </a>
        </div>
      </div>

      <!-- Interactive UI Mockup of MonoView -->
      <div class="max-w-4xl mx-auto border border-monoEdge bg-monoBg">
        <!-- Custom Black Title Bar -->
        <div class="h-9 bg-monoBg border-b border-monoLine flex items-center justify-between pl-3 select-none">
          <div class="flex items-center gap-2">
            <svg class="w-4 h-4 shrink-0" aria-hidden="true">
              <use href="#monoview-logo"></use>
            </svg>
            <span class="text-xs font-semibold tracking-tight text-monoFg">MonoView</span>
          </div>

          <div id="mockup-title" class="hidden sm:block text-xs font-mono text-[#d0d0d0] truncate px-2">
            ridge_01.png &nbsp;·&nbsp; 1 / 3
          </div>

          <div class="flex items-center h-full text-xs text-monoFg">
            <button type="button" title="Minimize" class="tb-btn h-full px-3.5 text-[11px] leading-none" aria-label="Minimize">—</button>
            <button type="button" title="Maximize" class="tb-btn h-full px-3.5 text-[11px] leading-none" aria-label="Maximize">□</button>
            <button type="button" title="Close" class="tb-btn h-full px-3.5 text-[11px] leading-none" aria-label="Close">✕</button>
          </div>
        </div>

        <!-- Flat Toolbar -->
        <div class="bg-monoPanel border-b border-monoLine flex flex-wrap items-center justify-between px-1 text-xs font-sans">
          <div class="flex flex-wrap items-center">
            <span class="tb-btn px-2.5 py-2 cursor-pointer text-monoFg" title="Open image(s) (Ctrl+O)" onclick="mockupToast('Ctrl+O to open local images')">Open</span>
            <span class="tb-btn px-2.5 py-2 cursor-pointer text-monoFg" title="Open folder (Ctrl+D)" onclick="mockupToast('Ctrl+D to open a folder')">Folder</span>
            <span class="w-px h-4 bg-monoLine mx-1"></span>
            <button type="button" id="btn-prev" class="tb-btn px-2.5 py-2 text-monoFg" title="Previous image (←)">◀</button>
            <button type="button" id="btn-next" class="tb-btn px-2.5 py-2 text-monoFg" title="Next image (→)">▶</button>
            <span class="w-px h-4 bg-monoLine mx-1"></span>
            <button type="button" id="btn-zoom-out" class="tb-btn px-2.5 py-2 font-mono text-monoFg" title="Zoom out (−)">−</button>
            <button type="button" id="btn-zoom-in" class="tb-btn px-2.5 py-2 font-mono text-monoFg" title="Zoom in (+)">+</button>
            <button type="button" id="btn-fit" class="tb-btn px-2.5 py-2 text-monoFg" title="Fit to window (0)">Fit</button>
            <button type="button" id="btn-actual" class="tb-btn px-2.5 py-2 font-mono text-monoFg" title="Actual size (1)">1:1</button>
            <span class="w-px h-4 bg-monoLine mx-1"></span>
            <button type="button" id="btn-rot-l" class="tb-btn px-2.5 py-2 text-monoFg" title="Rotate left (Shift+R)">↺</button>
            <button type="button" id="btn-rot-r" class="tb-btn px-2.5 py-2 text-monoFg" title="Rotate right (R)">↻</button>
            <span class="w-px h-4 bg-monoLine mx-1 hidden sm:block"></span>
            <button type="button" id="btn-slide" class="tb-btn px-2.5 py-2 text-monoFg hidden sm:inline-block" title="Slideshow (S)">Slideshow</button>
            <button type="button" id="btn-bg" class="tb-btn px-2.5 py-2 text-monoFg" title="Toggle black/white background (B)">◐</button>
          </div>
          <button type="button" id="btn-help" class="tb-btn px-3 py-2 font-bold text-monoFg" title="Shortcuts (F1)">?</button>
        </div>

        <!-- Interactive Canvas Area -->
        <div id="mockup-canvas" class="relative bg-monoBg h-72 sm:h-96 w-full overflow-hidden flex items-center justify-center">
          <!-- Floating Toast inside canvas -->
          <div id="mockup-toast" class="pointer-events-none opacity-0 transition-opacity duration-150 absolute top-4 left-1/2 -translate-x-1/2 z-20 bg-monoBg border border-monoEdge px-3.5 py-1.5 text-xs font-mono text-monoFg">
            100%
          </div>

          <!-- Sample Monochrome Geometric / Landscape Graphic -->
          <div id="mockup-art" class="flex items-center justify-center w-full h-full p-6">
            <svg id="sample-svg" viewBox="0 0 600 340" class="w-full max-w-lg h-auto border border-[#3a3a3a]">
              <!-- Rendered dynamically by JS for prev/next cycling -->
            </svg>
          </div>
        </div>

        <!-- Bottom Status Bar -->
        <div class="h-7 bg-monoPanel border-t border-monoLine px-3 flex items-center justify-between text-[11px] font-mono">
          <span id="mockup-status" class="text-monoDim truncate">
            1 / 3 &nbsp;·&nbsp; 1920 × 1080 &nbsp;·&nbsp; PNG · RGBA &nbsp;·&nbsp; 2.4 MB
          </span>
          <span id="mockup-zoom" class="text-monoFg font-semibold ml-3">100%</span>
        </div>
      </div>

      <p class="text-center text-xs font-mono text-monoDim mt-4">
        Interactive preview — try Prev/Next, Zoom, Rotate, or the ◐ B/W background toggle above.
      </p>
    </section>

    <!-- 3. Key Features Grid -->
    <section id="features" class="border-t border-monoLine bg-monoPanel/40">
      <div class="max-w-6xl mx-auto px-4 sm:px-6 py-16 sm:py-24">
        <div class="mb-10 sm:mb-12">
          <h2 class="text-xs font-mono uppercase tracking-widest text-monoDim mb-2">Features</h2>
          <p class="text-2xl sm:text-3xl font-semibold tracking-tight">Built to get out of the way.</p>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 border-t border-l border-monoLine">
          <!-- Feature 1 -->
          <div class="border-r border-b border-monoLine p-6 bg-monoBg">
            <div class="font-mono text-xs text-monoDim mb-3">01</div>
            <h3 class="text-base font-semibold mb-2">Zero-Chrome Monochrome UI</h3>
            <p class="text-sm text-monoDim leading-relaxed">
              Custom borderless black title bar, high-DPI crisp rendering on Windows, and hover-inverting flat controls.
            </p>
          </div>

          <!-- Feature 2 -->
          <div class="border-r border-b border-monoLine p-6 bg-monoBg">
            <div class="font-mono text-xs text-monoDim mb-3">02</div>
            <h3 class="text-base font-semibold mb-2">Fast Viewport Rendering</h3>
            <p class="text-sm text-monoDim leading-relaxed">
              Only the visible region is resampled at any zoom level (2% to 6400%), paired with a 5-item decoded image cache (~60M pixel budget) and background neighbor prefetching.
            </p>
          </div>

          <!-- Feature 3 -->
          <div id="formats" class="border-r border-b border-monoLine p-6 bg-monoBg">
            <div class="font-mono text-xs text-monoDim mb-3">03</div>
            <h3 class="text-base font-semibold mb-2">Broad Format Support</h3>
            <p class="text-sm text-monoDim leading-relaxed">
              Standard formats via Pillow plus optional animated GIF/WEBP/APNG (up to 500 frames), HEIC/AVIF, camera RAW (CR2, CR3, NEF, ARW, DNG, ORF, RW2, RAF, PEF, SRW), and SVG/SVGZ.
            </p>
          </div>

          <!-- Feature 4 -->
          <div class="border-r border-b border-monoLine p-6 bg-monoBg">
            <div class="font-mono text-xs text-monoDim mb-3">04</div>
            <h3 class="text-base font-semibold mb-2">Natural Windows Sorting</h3>
            <p class="text-sm text-monoDim leading-relaxed">
              Matches Windows Explorer logical sorting (<span class="font-mono text-monoFg">img2</span> before <span class="font-mono text-monoFg">img10</span>) using <span class="font-mono text-monoFg">StrCmpLogicalW</span>.
            </p>
          </div>

          <!-- Feature 5 -->
          <div class="border-r border-b border-monoLine p-6 bg-monoBg">
            <div class="font-mono text-xs text-monoDim mb-3">05</div>
            <h3 class="text-base font-semibold mb-2">Slideshow &amp; Safe Delete</h3>
            <p class="text-sm text-monoDim leading-relaxed">
              Adjustable slideshow intervals (1–30s), black/white canvas toggle for transparent PNGs, and safe Recycle Bin deletion.
            </p>
          </div>

          <!-- Feature 6 -->
          <div class="border-r border-b border-monoLine p-6 bg-monoBg">
            <div class="font-mono text-xs text-monoDim mb-3">06</div>
            <h3 class="text-base font-semibold mb-2">Portable Single-File .exe</h3>
            <p class="text-sm text-monoDim leading-relaxed">
              No installer, no telemetry, no background services—just download <span class="font-mono text-monoFg">MonoView.exe</span> and run on Windows.
            </p>
          </div>
        </div>
      </div>
    </section>

    <!-- 4. Keyboard & Mouse Shortcuts Table -->
    <section id="shortcuts" class="border-t border-monoLine">
      <div class="max-w-4xl mx-auto px-4 sm:px-6 py-16 sm:py-24">
        <div class="mb-10">
          <h2 class="text-xs font-mono uppercase tracking-widest text-monoDim mb-2">Shortcuts</h2>
          <p class="text-2xl sm:text-3xl font-semibold tracking-tight">Keyboard &amp; Mouse</p>
        </div>

        <div class="border border-monoLine bg-monoPanel">
          <div class="grid grid-cols-1 divide-y divide-monoLine font-mono text-xs sm:text-sm">
            <div class="grid grid-cols-2 px-4 sm:px-6 py-3">
              <span class="text-monoFg font-medium">← / →</span>
              <span class="text-monoDim">Previous / next image</span>
            </div>
            <div class="grid grid-cols-2 px-4 sm:px-6 py-3">
              <span class="text-monoFg font-medium">Home / End</span>
              <span class="text-monoDim">First / last image</span>
            </div>
            <div class="grid grid-cols-2 px-4 sm:px-6 py-3">
              <span class="text-monoFg font-medium">Mouse wheel</span>
              <span class="text-monoDim">Zoom at cursor</span>
            </div>
            <div class="grid grid-cols-2 px-4 sm:px-6 py-3">
              <span class="text-monoFg font-medium">+ / −</span>
              <span class="text-monoDim">Zoom in / out</span>
            </div>
            <div class="grid grid-cols-2 px-4 sm:px-6 py-3">
              <span class="text-monoFg font-medium">0</span>
              <span class="text-monoDim">Fit to window</span>
            </div>
            <div class="grid grid-cols-2 px-4 sm:px-6 py-3">
              <span class="text-monoFg font-medium">1</span>
              <span class="text-monoDim">Actual size (100%)</span>
            </div>
            <div class="grid grid-cols-2 px-4 sm:px-6 py-3">
              <span class="text-monoFg font-medium">R / Shift+R</span>
              <span class="text-monoDim">Rotate right / left</span>
            </div>
            <div class="grid grid-cols-2 px-4 sm:px-6 py-3">
              <span class="text-monoFg font-medium">F11 / F / double-click</span>
              <span class="text-monoDim">Fullscreen</span>
            </div>
            <div class="grid grid-cols-2 px-4 sm:px-6 py-3">
              <span class="text-monoFg font-medium">S &nbsp;[ &nbsp;]</span>
              <span class="text-monoDim">Slideshow / slower, faster</span>
            </div>
            <div class="grid grid-cols-2 px-4 sm:px-6 py-3">
              <span class="text-monoFg font-medium">B</span>
              <span class="text-monoDim">Black / white background</span>
            </div>
            <div class="grid grid-cols-2 px-4 sm:px-6 py-3">
              <span class="text-monoFg font-medium">Ctrl+O</span>
              <span class="text-monoDim">Open image(s)</span>
            </div>
            <div class="grid grid-cols-2 px-4 sm:px-6 py-3">
              <span class="text-monoFg font-medium">Ctrl+D</span>
              <span class="text-monoDim">Open folder</span>
            </div>
            <div class="grid grid-cols-2 px-4 sm:px-6 py-3">
              <span class="text-monoFg font-medium">Ctrl+E</span>
              <span class="text-monoDim">Show file in folder</span>
            </div>
            <div class="grid grid-cols-2 px-4 sm:px-6 py-3">
              <span class="text-monoFg font-medium">Delete</span>
              <span class="text-monoDim">Move to Recycle Bin</span>
            </div>
            <div class="grid grid-cols-2 px-4 sm:px-6 py-3">
              <span class="text-monoFg font-medium">Esc</span>
              <span class="text-monoDim">Leave fullscreen / close help</span>
            </div>
            <div class="grid grid-cols-2 px-4 sm:px-6 py-3">
              <span class="text-monoFg font-medium">F1</span>
              <span class="text-monoDim">Toggle help overlay</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- 5. Download & Setup Section -->
    <section id="download" class="border-t border-monoLine bg-monoPanel/40">
      <div class="max-w-4xl mx-auto px-4 sm:px-6 py-16 sm:py-24">
        <div class="border border-monoEdge bg-monoBg p-8 sm:p-12 text-center">
          <svg class="w-10 h-10 mx-auto mb-5" aria-hidden="true">
            <use href="#monoview-logo"></use>
          </svg>
          <h2 class="text-2xl sm:text-3xl font-semibold tracking-tight mb-3">
            Download MonoView
          </h2>
          <p class="text-sm text-monoDim max-w-lg mx-auto mb-8 leading-relaxed">
            Portable single-file executable for Windows. Point this button to your latest GitHub Releases asset to ship directly to users.
          </p>

          <a href="https://github.com/yourusername/monoview/releases/latest/download/MonoView.exe"
             class="btn-invert-solid inline-flex items-center justify-center gap-2 px-8 py-3.5 text-sm font-medium mb-8">
            <span>Download MonoView.exe</span>
            <span class="font-mono text-xs">Windows</span>
          </a>

          <div class="border-t border-monoLine pt-6 text-left max-w-xl mx-auto space-y-3">
            <p class="text-xs font-mono uppercase tracking-wider text-monoDim">Quick Tips</p>
            <p class="text-xs sm:text-sm text-monoDim leading-relaxed">
              • <span class="text-monoFg">File association:</span> Right-click any image → Open with → Choose another app → select <span class="font-mono text-monoFg">MonoView.exe</span>.
            </p>
            <p class="text-xs sm:text-sm text-monoDim leading-relaxed">
              • <span class="text-monoFg">Run from source:</span>
              <code class="font-mono text-xs bg-monoPanel border border-monoLine px-1.5 py-0.5 text-monoFg ml-1">python mono_image_viewer.py</code>
            </p>
          </div>
        </div>
      </div>
    </section>

  </main>

  <!-- 6. Minimal Footer -->
  <footer class="border-t border-monoLine bg-monoBg">
    <div class="max-w-6xl mx-auto px-4 sm:px-6 h-16 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs font-mono text-monoDim">
      <div class="flex items-center gap-2">
        <span class="text-monoFg">MonoView</span>
        <span>·</span>
        <span>© 2026</span>
      </div>
      <a href="https://github.com/yourusername/monoview" target="_blank" rel="noopener noreferrer"
         class="hover:text-monoFg transition-colors">
        github.com/yourusername/monoview
      </a>
    </div>
  </footer>

  <!-- Interactive Mockup Script -->
  <script>
    (function () {
      const samples = [
        {
          name: 'ridge_01.png',
          dims: '1920 × 1080',
          fmt: 'PNG · RGBA',
          size: '2.4 MB',
          svg: `
            <rect width="600" height="340" fill="#000000"/>
            <circle cx="450" cy="95" r="34" fill="#ffffff"/>
            <polygon points="0,340 0,220 120,130 230,210 340,115 470,225 600,155 600,340" fill="#1a1a1a" stroke="#ffffff" stroke-width="1.5"/>
            <polygon points="0,340 0,260 155,185 285,265 420,175 600,255 600,340" fill="#0a0a0a" stroke="#8c8c8c" stroke-width="1"/>
            <line x1="0" y1="295" x2="600" y2="295" stroke="#262626" stroke-width="1"/>
          `
        },
        {
          name: 'grid_02.svg',
          dims: '1200 × 680',
          fmt: 'SVG · RGBA',
          size: '14.2 KB',
          svg: `
            <rect width="600" height="340" fill="#000000"/>
            <g stroke="#262626" stroke-width="1">
              <line x1="150" y1="0" x2="150" y2="340"/>
              <line x1="300" y1="0" x2="300" y2="340"/>
              <line x1="450" y1="0" x2="450" y2="340"/>
              <line x1="0" y1="85" x2="600" y2="85"/>
              <line x1="0" y1="170" x2="600" y2="170"/>
              <line x1="0" y1="255" x2="600" y2="255"/>
            </g>
            <circle cx="300" cy="170" r="95" fill="none" stroke="#ffffff" stroke-width="2"/>
            <rect x="232" y="102" width="136" height="136" fill="none" stroke="#8c8c8c" stroke-width="1.5" transform="rotate(45 300 170)"/>
            <circle cx="300" cy="170" r="14" fill="#ffffff"/>
          `
        },
        {
          name: 'horizon_03.jpg',
          dims: '3840 × 2160',
          fmt: 'JPEG · RGB',
          size: '4.1 MB',
          svg: `
            <rect width="600" height="340" fill="#050505"/>
            <rect x="0" y="0" width="600" height="190" fill="#000000"/>
            <line x1="0" y1="190" x2="600" y2="190" stroke="#ffffff" stroke-width="2"/>
            <circle cx="300" cy="190" r="64" fill="none" stroke="#ffffff" stroke-width="1.5"/>
            <g stroke="#8c8c8c" stroke-width="1">
              <line x1="160" y1="215" x2="440" y2="215"/>
              <line x1="205" y1="240" x2="395" y2="240"/>
              <line x1="240" y1="265" x2="360" y2="265"/>
              <line x1="270" y1="290" x2="330" y2="290"/>
            </g>
          `
        }
      ];

      let index = 0;
      let zoom = 1.0;
      let rotation = 0;
      let bgWhite = false;
      let toastTimer = null;

      const svgEl = document.getElementById('sample-svg');
      const artEl = document.getElementById('mockup-art');
      const canvasEl = document.getElementById('mockup-canvas');
      const titleEl = document.getElementById('mockup-title');
      const statusEl = document.getElementById('mockup-status');
      const zoomEl = document.getElementById('mockup-zoom');
      const toastEl = document.getElementById('mockup-toast');
      const btnBg = document.getElementById('btn-bg');

      function showToast(msg) {
        toastEl.textContent = msg;
        toastEl.style.opacity = '1';
        clearTimeout(toastTimer);
        toastTimer = setTimeout(() => {
          toastEl.style.opacity = '0';
        }, 900);
      }
      window.mockupToast = showToast;

      function render() {
        const s = samples[index];
        svgEl.innerHTML = s.svg;
        titleEl.innerHTML = `${s.name} &nbsp;·&nbsp; ${index + 1} / ${samples.length}`;
        statusEl.innerHTML = `${index + 1} / ${samples.length} &nbsp;·&nbsp; ${s.dims} &nbsp;·&nbsp; ${s.fmt} &nbsp;·&nbsp; ${s.size}`;
        zoomEl.textContent = `${Math.round(zoom * 100)}%`;
        artEl.style.transform = `scale(${zoom}) rotate(${rotation}deg)`;
        canvasEl.style.backgroundColor = bgWhite ? '#ffffff' : '#000000';
        btnBg.classList.toggle('active', bgWhite);
      }

      document.getElementById('btn-prev').addEventListener('click', () => {
        index = (index - 1 + samples.length) % samples.length;
        rotation = 0;
        render();
      });

      document.getElementById('btn-next').addEventListener('click', () => {
        index = (index + 1) % samples.length;
        rotation = 0;
        render();
      });

      document.getElementById('btn-zoom-in').addEventListener('click', () => {
        zoom = Math.min(2.5, +(zoom * 1.25).toFixed(2));
        render();
        showToast(`${Math.round(zoom * 100)}%`);
      });

      document.getElementById('btn-zoom-out').addEventListener('click', () => {
        zoom = Math.max(0.4, +(zoom / 1.25).toFixed(2));
        render();
        showToast(`${Math.round(zoom * 100)}%`);
      });

      document.getElementById('btn-fit').addEventListener('click', () => {
        zoom = 1.0;
        render();
        showToast('Fit (100%)');
      });

      document.getElementById('btn-actual').addEventListener('click', () => {
        zoom = 1.25;
        render();
        showToast('1:1');
      });

      document.getElementById('btn-rot-r').addEventListener('click', () => {
        rotation = (rotation + 90) % 360;
        render();
        showToast(`Rotated ${rotation}°`);
      });

      document.getElementById('btn-rot-l').addEventListener('click', () => {
        rotation = (rotation - 90 + 360) % 360;
        render();
        showToast(`Rotated ${rotation}°`);
      });

      btnBg.addEventListener('click', () => {
        bgWhite = !bgWhite;
        render();
        showToast(bgWhite ? 'Background: White' : 'Background: Black');
      });

      document.getElementById('btn-slide').addEventListener('click', () => {
        showToast('Slideshow: 3s interval (S)');
      });

      document.getElementById('btn-help').addEventListener('click', () => {
        document.getElementById('shortcuts').scrollIntoView({ behavior: 'smooth' });
      });

      render();
    })();
  </script>
</body>
</html>
