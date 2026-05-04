import os
import base64
import tempfile
import sys
from pathlib import Path

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QMessageBox,
    QGridLayout, QCheckBox, QPushButton, QStyleFactory,
    QVBoxLayout, QComboBox, QTabWidget, QSlider,
    QScrollArea, QHBoxLayout, QFileDialog, QToolTip
)
from PyQt5.QtCore import Qt, QPoint
from PyQt5.QtGui import QIcon, QPixmap

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure

import pandas as pd
import numpy as np

v            = '1.0'
date         = '27/03/2026'
appName      = '- Sets Line Charts'

# ###############################################################
#                  FUNCTION: GET THE YAZAKI LOGO                # 
# Returns a .png file path with a 32x32 Yazaki logo             #
# ###############################################################

# ── Yazaki Logo (embedded base64) ────────────────────────────────────────────
def resource_path(relative_path):
    base_path = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)

def get_yazaki_logo_path():
    b64 = """
iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAACXBIWXMAAA7E
AAAOxAGVKw4bAAAAGXRFWHRTb2Z0d2FyZQBBZG9iZSBJbWFnZVJlYWR5ccll
PAAAAJFJREFUWIXtkrsNwCAMRM+IDWjTRMr+M2QQStrMkFRIVsQ3YNL4VQgh
7ulsQFEURfkZiodrO+7V4S54In6xUsIFTwBrYKVIDM8KSItwAVN7aKzdJSQi
xQY4M9toHoGUyJDADJHmHah9QsA5Eg4MNMDpaUNEoFXkHT5doCaSEvi8AyVS
QTlEGuDwNnrEREUUReE8+Bc2eqe0SycAAAAASUVORK5CYII=
""".strip()
    data = base64.b64decode(b64)
    with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as f:
        f.write(data)
    return f.name

# ###############################################################
#                  FUNCTION: GET THE YAZAKI LOGO                # 
#                              ZOOM                             #
# ###############################################################
class HeatmapCanvas(FigureCanvas):
    """Canvas to display the heatmap using matplotlib with zoom functionality"""
    
    def __init__(self, parent=None):                    
        self.fig = Figure(figsize=(8, 6), dpi=88)
        self.axes = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setParent(parent)
        
        # Connect mouse scroll to zoom
        self.mpl_connect("scroll_event", self.on_scroll)

        self.draw()

        # Configure chart style
        self.fig.patch.set_facecolor('white')
        self.axes.set_facecolor('white')
        
        # Reduce margins so the chart occupies more canvas area
        self.fig.subplots_adjust(left=0.05, right=0.95, top=0.95, bottom=0.08)
        
        # Prevent tight_layout from recalculating margins when adding text
        self.fig.set_tight_layout(False)

        # Zoom variables
        self.original_xlim = None
        self.original_ylim = None
        self.zoom_factor = 1.1

         # Save original limits for zoom reset
        if self.original_xlim is None:
            self.original_xlim = self.axes.get_xlim()
            self.original_ylim = self.axes.get_ylim()
        
        # Adjust layout
        self.fig.tight_layout()
        self.draw()
    

    def on_scroll(self, event):
        """Handle zoom with mouse wheel"""
        
        if event.inaxes != self.axes:
            return
        
        # Determine zoom direction
        if event.button == 'up':
            scale_factor = 1 / self.zoom_factor  # Zoom in
        elif event.button == 'down':
            scale_factor = self.zoom_factor      # Zoom out
        else:
            return
        
        # Get current limits
        xlim = self.axes.get_xlim()
        ylim = self.axes.get_ylim()
        
        # Calculate new center based on mouse position
        xdata = event.xdata
        ydata = event.ydata
        
        if xdata is None or ydata is None:
            return
        
        # Calculate new limits
        new_width = (xlim[1] - xlim[0]) * scale_factor
        new_height = (ylim[1] - ylim[0]) * scale_factor
        
        relx = (xlim[1] - xdata) / (xlim[1] - xlim[0])
        rely = (ylim[1] - ydata) / (ylim[1] - ylim[0])
        
        new_xlim = [xdata - new_width * (1-relx), xdata + new_width * relx]
        new_ylim = [ydata - new_height * (1-rely), ydata + new_height * rely]
        
        # Apply limits
        self.axes.set_xlim(new_xlim)
        self.axes.set_ylim(new_ylim)
        self.draw()
        
        # Auto-update text after scroll zoom
        if hasattr(self.parent(), 'show_values_checkbox') and not self.parent().show_values_checkbox.isChecked():
            # Clear previous texts and redraw with updated zoom
            for text in self.axes.texts[:]:
                text.remove()
            self.parent().add_cell_values_text()

    def reset_zoom(self):
        """Reset zoom to original view"""
        if self.original_xlim and self.original_ylim:
            self.axes.set_xlim(self.original_xlim)
            self.axes.set_ylim(self.original_ylim)
            self.draw()
            
            # Update text after reset
            if hasattr(self.parent(), 'show_values_checkbox') and not self.parent().show_values_checkbox.isChecked():
                for text in self.axes.texts[:]:
                    text.remove()
                self.parent().add_cell_values_text()





# ── CSV loading and parsing ───────────────────────────────────────────────────
def load_challenge_data(filename):
    """
    Returns dict:
        'timestamps' : list[float]          length = n_times
        'data'       : np.array (n_times, n_challenges, 32)  int32
    Each CSV row = 1 challenge (C1–C10).
    Each column group (timestamp + 32 hex) = 1 time / chart.
    """
    try:
        df = pd.read_csv(filename, header=None)
    except FileNotFoundError:
        _show_error(f"File '{filename}' not found.")
        return None

    n_rows = len(df)

    # For each row, extract column groups: (timestamp, [32 values])
    all_rows_groups = []

    for row_idx in range(n_rows):
        cells  = df.iloc[row_idx].tolist()
        groups = []
        i      = 0

        while i < len(cells):
            cell = cells[i]
            # Skip empty cells / separators
            if pd.isna(cell) or str(cell).strip() == '' or str(cell).strip().startswith('.'):
                i += 1
                continue

            # Try to read as timestamp (float)
            s = str(cell).strip()
            try:
                timestamp = float(s)
            except ValueError:
                i += 1
                continue

            # Read the next 32 hex values
            values = []
            j = i + 1
            while j < len(cells) and len(values) < 32:
                c = cells[j]
                if pd.isna(c) or str(c).strip() == '' or str(c).strip().startswith('.'):
                    break
                hex_s = str(c).strip().lstrip("'")
                try:
                    values.append(int(hex_s, 16))
                except ValueError:
                    break
                j += 1

            if values:
                values = (values + [0] * 32)[:32]
                groups.append((timestamp, values))

            i = j

        all_rows_groups.append(groups)

    # Dimensions: rows = challenges, column groups = times
    n_challenges = n_rows
    n_times      = max((len(g) for g in all_rows_groups), default=0)

    # data[time][challenge][byte]
    data       = np.zeros((n_times, n_challenges, 32), dtype=np.int32)
    timestamps = []

    for t in range(n_times):
        ts_values = []
        for ch in range(n_challenges):
            if t < len(all_rows_groups[ch]):
                ts_val, vals = all_rows_groups[ch][t]
                data[t, ch, :] = vals
                ts_values.append(ts_val)
        # Use the timestamp from the first row (C1) for each chart
        timestamps.append(ts_values[0] if ts_values else 0.0)

    print(f"[OK] {n_times} times  ×  {n_challenges} challenges  × 32 bytes")
    return {'timestamps': timestamps, 'data': data}


def _show_error(msg):
    box = QMessageBox()
    box.setIcon(QMessageBox.Critical)
    box.setWindowTitle("Error")
    box.setText(msg)
    box.exec()


# ── Main canvas ──────────────────────────────────────────────────────────────
class SubplotsCanvas(FigureCanvas):
    """
    Grid of mini-charts.
    Each cell = 1 time  →  n_challenges lines of 32 points.
    Layout: COLS columns  ×  ceil(n_times/COLS) rows.
    """

    def __init__(self, parent=None):
        self.fig = Figure(dpi=90)
        super().__init__(self.fig)
        self.setParent(parent)
        self.fig.patch.set_facecolor('white')
        self._axes   = None
        self._data   = None
        self._ts     = None
        self._cmap   = 'tab10'
        self._cols   = 5     # default columns

    # ── draw ────────────────────────────────────────────────────────────────
    def plot(self, data, timestamps, colormap='tab10', show_axes=False,
             n_cols=5, cell_px=220):
        """
        data        : (n_times, n_challenges, 32)
        timestamps  : list[float]
        cell_px     : approximate size in pixels of each mini-chart
        """
        self._data  = data
        self._ts    = timestamps
        self._cmap  = colormap
        self._cols  = n_cols

        n_times, n_challenges, n_bytes = data.shape
        n_rows = int(np.ceil(n_times / n_cols))

        self.fig.clear()

        # Total canvas size
        fig_w = n_cols  * cell_px / self.fig.dpi
        fig_h = n_rows  * cell_px / self.fig.dpi
        self.fig.set_size_inches(fig_w, fig_h)
        self.setMinimumSize(int(n_cols * cell_px), int(n_rows * cell_px))
        self.resize(int(n_cols * cell_px), int(n_rows * cell_px))

        self._axes = self.fig.subplots(n_rows, n_cols, squeeze=False)

        # Palette: one line per challenge
        cmap_obj = __import__('matplotlib.pyplot', fromlist=['get_cmap']).get_cmap(colormap)
        colors   = [cmap_obj(j / max(n_challenges - 1, 1)) for j in range(n_challenges)]

        x          = np.arange(n_bytes)
        global_min = data.min()
        global_max = data.max()

        for idx in range(n_rows * n_cols):
            row_i = idx // n_cols
            col_j = idx %  n_cols
            ax    = self._axes[row_i][col_j]

            if idx < n_times:
                # ── plot the n_challenges lines ─────────────────────────
                for ch in range(n_challenges):
                    ax.plot(x, data[idx, ch, :],
                            color=colors[ch],
                            linewidth=1.2,
                            alpha=0.85)

                ax.set_ylim(global_min - 5, global_max + 5)
                ax.set_xlim(-0.5, n_bytes - 0.5)

                # Title: timestamp
                ts_val = timestamps[idx] if timestamps else idx
                ax.set_title(f't={idx+1}', fontsize=10, pad=2, fontweight='bold')
                # ax.set_title(f't={ts_val:.5f}s', fontsize=6, pad=2, fontweight='bold')


                if show_axes:
                    ax.tick_params(axis='y', labelsize=7)
                    ax.set_ylabel('Value', fontsize=7, labelpad=2)
                    ax.set_xticks([])
                else:
                    ax.set_xticks([])
                    ax.set_yticks([])

                for spine in ax.spines.values():
                    spine.set_linewidth(0.4)
                    spine.set_color('#bbbbbb')

            else:
                # Empty cell (when n_times doesn't fill the last row)
                ax.set_visible(False)

        if show_axes:
            self.fig.subplots_adjust(
                left=0.06, right=0.99,
                top=0.97,  bottom=0.08,
                hspace=0.45, wspace=0.25
            )
        else:
            self.fig.subplots_adjust(
                left=0.01, right=0.99,
                top=0.97,  bottom=0.01,
                hspace=0.30, wspace=0.06
            )
        self.draw()

    # ── cell info on click ──────────────────────────────────────────────────
    def get_cell_info(self, event):
        if self._axes is None or event.inaxes is None:
            return None
        n_rows, n_cols = self._axes.shape
        for r in range(n_rows):
            for c in range(n_cols):
                if self._axes[r][c] == event.inaxes:
                    idx = r * n_cols + c
                    n_times = self._data.shape[0]
                    if idx < n_times:
                        return idx   # time index
        return None


# ── Main window ──────────────────────────────────────────────────────────────
class TimedChallenges_GUI(QMainWindow):
    def __init__(self, csv_path):
        super().__init__()
        self.csv_path = csv_path
        self.setWindowTitle(f'Yazaki {appName}')
        self.setWindowIcon(QIcon(get_yazaki_logo_path()))
        self.challenge_data = None

        self._apply_stylesheet()

        central = QWidget(self)
        self.setCentralWidget(central)
        main_layout = QGridLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)

        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs, 0, 0)

        self._build_home_tab()

    # ── stylesheet ───────────────────────────────────────────────────────────
    def _apply_stylesheet(self):
        self.setStyleSheet("""
QPushButton:disabled { background-color: #cccccc; color: #888888; }
QCheckBox  { font-size: 11px; padding: 6px; }
QCheckBox::indicator {
    width: 15px; height: 15px;
    background-color: #f0f0f0;
    border: 2px solid #1877F2;
    border-radius: 3px;
}
QCheckBox::indicator:checked { background-color: #1877F2; }
QPushButton#btn {
    background-color: #1877F2; color: white;
    font-weight: bold; padding: 4px 10px; border-radius: 4px;
}
QPushButton#btn:hover    { background-color: #1565C0; }
QPushButton#btn:pressed  { background-color: #0a4da2; }
QPushButton#btn:disabled { background-color: #A9D1F7; color: #d6e4f2; }
QScrollBar:vertical   { width: 20px; background: #c0c0c0; }
QScrollBar:horizontal { height: 20px; background: #c0c0c0; }
QScrollBar::handle:vertical   { background: #666666; border-radius: 4px; min-height: 20px; }
QScrollBar::handle:horizontal { background: #666666; border-radius: 4px; min-width: 20px; }
QScrollBar::handle:vertical:hover   { background: #555555; }
QScrollBar::handle:horizontal:hover { background: #555555; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QComboBox { padding: 2px 6px; }
""")

    # ── Home tab ─────────────────────────────────────────────────────────────
    def _build_home_tab(self):
        tab = QWidget()
        self.tabs.addTab(tab, 'Home')
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ── control bar ──────────────────────────────────────────────────────
        ctrl_bar = QWidget()
        ctrl_bar.setFixedHeight(48)
        ctrl_bar.setStyleSheet("background:#f5f5f5; border-bottom:1px solid #aaaaaa;")
        bar_layout = QHBoxLayout(ctrl_bar)
        bar_layout.setContentsMargins(6, 2, 6, 2)
        bar_layout.setSpacing(8)

        # Toolbar row + controls in the same QHBoxLayout
        toolbar_row = QWidget()
        toolbar_row_layout = QHBoxLayout(toolbar_row)
        toolbar_row_layout.setContentsMargins(0, 0, 0, 0)
        toolbar_row_layout.setSpacing(6)


        # Toolbar matplotlib
        self.canvas = SubplotsCanvas(self)
        self.toolbar = NavigationToolbar(self.canvas, self)
        self.toolbar.setStyleSheet("QToolBar{background:#f5f5f5;border:none;}")
        # Remove the save button from toolbar
        for action in self.toolbar.actions():
            if action.text() == 'Save':
                self.toolbar.removeAction(action)
        bar_layout.addWidget(self.toolbar)

        bar_layout.addWidget(self._sep())

        # Colormap
        bar_layout.addWidget(QLabel("Colors:"))
        self.cmap_combo = QComboBox()
        self.cmap_combo.addItems([
            'tab10', 'tab20', 'Set1', 'Set2', 'Set3',
            'viridis', 'plasma', 'inferno', 'magma',
            'hot', 'cool', 'winter', 'spring'
        ])
        self.cmap_combo.currentTextChanged.connect(self._refresh)
        bar_layout.addWidget(self.cmap_combo)

        bar_layout.addWidget(self._sep())

        # Cell size
        bar_layout.addWidget(QLabel("Size:"))
        self.size_slider = QSlider(Qt.Horizontal)
        self.size_slider.setRange(400, 1000)
        self.size_slider.setValue(220)
        self.size_slider.setFixedWidth(90)
        self.size_slider.setToolTip("Size of each mini-chart (px)")
        self.size_slider.valueChanged.connect(self._refresh)
        bar_layout.addWidget(self.size_slider)

        bar_layout.addWidget(self._sep())

        # Show axes
        self.axes_cb = QCheckBox("Show axes")
        self.axes_cb.toggled.connect(self._refresh)
        bar_layout.addWidget(self.axes_cb)

        bar_layout.addStretch()

        # Info label (click on cell)
        self.info_lbl = QLabel("Click on a chart to see details")
        self.info_lbl.setStyleSheet("font-size:10px; color:#444; padding:2px 6px;")
        bar_layout.addWidget(self.info_lbl)

        # Logo
        logo_lbl = QLabel()
        px = QPixmap(resource_path('yazaki_logo.png'))
        if not px.isNull():
            logo_lbl.setPixmap(px.scaledToWidth(80, Qt.SmoothTransformation))
        else:
            logo_lbl.setText("Yazaki")
        bar_layout.addWidget(logo_lbl)

        layout.addWidget(ctrl_bar)

        # ── scroll area with canvas ──────────────────────────────────────────
        self.scroll = QScrollArea()
        self.scroll.setWidget(self.canvas)
        self.scroll.setWidgetResizable(False)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        layout.addWidget(self.scroll, 1)

        # Click on canvas → info
        self.canvas.mpl_connect('button_press_event', self._on_click)

        # Hover on canvas → tooltip
        self.canvas.mpl_connect('motion_notify_event', self._on_hover)
        self.canvas.setMouseTracking(True)

        # Load data
        self._load()

    # ── helpers ──────────────────────────────────────────────────────────────
    def _sep(self):
        lbl = QLabel("|")
        lbl.setStyleSheet("color:#bbbbbb; font-size:16px;")
        return lbl

    def _load(self):
        result = load_challenge_data(self.csv_path)
        if result is None:
            QApplication.instance().quit()
            sys.exit(0)
        self.challenge_data = result
        n_t, n_ch, n_b = result['data'].shape
        self.info_lbl.setText(
            f"{n_t} Times  ×  {n_ch} Random Numbers  ×  {n_b} Bytes  —  Click for details"
        )
        self._refresh()
        self._auto_save_pdf(5, self.size_slider.value())

    def _refresh(self):
        if self.challenge_data is None:
            return
        n_cols   = 5
        cell_px  = self.size_slider.value()

        self.canvas.plot(
            data       = self.challenge_data['data'],
            timestamps = self.challenge_data['timestamps'],
            colormap   = self.cmap_combo.currentText(),
            show_axes  = self.axes_cb.isChecked(),
            n_cols     = n_cols,
            cell_px    = cell_px,
        )

    def _on_click(self, event):
        idx = self.canvas.get_cell_info(event)
        if idx is None:
            return
        data = self.challenge_data['data']
        ts   = self.challenge_data['timestamps']
        n_ch = data.shape[1]
        means = [f"C{j+1}:{data[idx,j,:].mean():.0f}" for j in range(n_ch)]
        self.info_lbl.setText(
            f"Time {idx+1}  t={ts[idx]:.5f}s  |  "
            + "  ".join(means)
        )

    def _on_hover(self, event):
        idx = self.canvas.get_cell_info(event)
        if idx is None or self.challenge_data is None:
            QToolTip.hideText()
            return
        data = self.challenge_data['data']
        ts   = self.challenge_data['timestamps']
        n_ch = data.shape[1]
        ts_val = ts[idx] if ts else idx


        # Get line colors from current colormap
        cmap_name = self.cmap_combo.currentText()
        cmap_obj = __import__('matplotlib.pyplot', fromlist=['get_cmap']).get_cmap(cmap_name)
        colors = [cmap_obj(j / max(n_ch - 1, 1)) for j in range(n_ch)]

        lines = [f"<b>Time {idx+1}  t={ts_val:.5f}s</b>"]
        for ch in range(n_ch):
            r, g, b = [int(c * 255) for c in colors[ch][:3]]
            color_hex = f"#{r:02X}{g:02X}{b:02X}"
            vals = data[idx, ch, :]
            dec_vals = " ".join(f"{v}" for v in vals)
            color_line = (f'<span style="background-color:{color_hex};'
                          f'display:inline-block;width:30px;height:3px;'
                          f'vertical-align:middle;">&nbsp;&nbsp;&nbsp;&nbsp;</span>')
            lines.append(f"  C{(ch+1):02d}: {color_line} {dec_vals}")
        tooltip_text = "<pre style='margin:0;'>" + "<br>".join(lines) + "</pre>"
        global_pos = self.canvas.mapToGlobal(
            QPoint(int(event.x), int(self.canvas.height() - event.y))
        )
        QToolTip.showText(global_pos, tooltip_text, self.canvas)

    def _auto_save_pdf(self, n_cols, cell_px):
        # Always save with show_axes enabled
        import glob
        from datetime import datetime
        now = datetime.now()
        date_str = now.strftime("%Y%m%d")
        time_str = now.strftime("%I.%M %p").lstrip("0")

        img_name = f"TS003_TimePinningTest_{date_str}_{time_str}.png"

        if getattr(sys, 'frozen', False):
            base_dir = os.path.dirname(sys.executable)
        else:
            base_dir = os.path.dirname(os.path.abspath(__file__))

        # Remove any previous image files matching the pattern
        for old_img in glob.glob(os.path.join(base_dir, "TS003_TimePinningTest_*.png")):
            try:
                os.remove(old_img)
                print(f"[IMG] Removed old: {old_img}")
            except OSError:
                pass

        pdf_canvas = SubplotsCanvas()
        pdf_canvas.plot(
            data       = self.challenge_data['data'],
            timestamps = self.challenge_data['timestamps'],
            colormap   = self.cmap_combo.currentText(),
            show_axes  = True,
            n_cols     = n_cols,
            cell_px    = cell_px,
        )

        img_path = os.path.join(base_dir, img_name)
        pdf_canvas.fig.savefig(img_path, dpi=150, bbox_inches='tight')
        print(f"[IMG] Auto-saved: {img_path}")


# ── Entry point ──────────────────────────────────────────────────────────────
if __name__ == '__main__':
    import glob 
    app = QApplication(sys.argv)
    app.setStyle(QStyleFactory.create("Fusion"))

    # Accept path and filename as command-line arguments:
    #   python SetsLineCharts.pyw "C:\path\to\file.csv"
    #   python SetsLineCharts.pyw "C:\path\to" "file.csv"
    if len(sys.argv) >= 3:
        csv_path = str(Path(sys.argv[1]) / sys.argv[2])
    elif len(sys.argv) == 2:
        csv_path = sys.argv[1]
    else:
        # Auto-detect: find the first .csv near the executable/script
        import glob
        if getattr(sys, 'frozen', False):
            script_dir = os.path.dirname(sys.executable)
        else:
            script_dir = os.path.dirname(os.path.abspath(__file__))
        
        csv_files = []
        # 1) Look in the script's own directory
        csv_files = glob.glob(os.path.join(script_dir, '*.csv'))
        # 2) If not found, search recursively in all subdirectories
        if not csv_files:
            csv_files = glob.glob(os.path.join(script_dir, '**', '*.csv'), recursive=True)
        # 3) Look in the parent directory
        if not csv_files:
            parent_dir = os.path.dirname(script_dir)
            csv_files = glob.glob(os.path.join(parent_dir, '*.csv'))
        # 4) Search recursively in sibling folders (parent's subdirectories)
        if not csv_files:
            parent_dir = os.path.dirname(script_dir)
            csv_files = glob.glob(os.path.join(parent_dir, '**', '*.csv'), recursive=True)

        if csv_files:
            csv_path = csv_files[0]
            print(f"[AUTO] CSV found: {csv_path}")
        else:
            # 3) If still not found, let the user pick one via file dialog
            csv_path, _ = QFileDialog.getOpenFileName(
                None, "Select CSV File", script_dir,
                "CSV Files (*.csv);;All Files (*)"
            )
            if not csv_path:
                _show_error(f"No CSV file found in:\n{script_dir}\n\nNo file was selected.")
                sys.exit(1)
            print(f"[USER] CSV selected: {csv_path}")
    win = TimedChallenges_GUI(csv_path)
    if sys.platform == 'win32':
        win.showMaximized()
    elif sys.platform == 'linux':
        win.showFullScreen()
    win.show()
    sys.exit(app.exec())