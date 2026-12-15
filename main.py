import os
import sys
import shutil
import ctypes
import subprocess
import platform
from pathlib import Path
from datetime import datetime

import psutil
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QLinearGradient, QBrush, QPen, QFont
from drag_edit import DragEditWidget
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QLabel, QPushButton,
    QVBoxLayout, QHBoxLayout, QGridLayout, QStackedWidget, QListWidget,
    QListWidgetItem, QMessageBox, QProgressBar, QSizePolicy
)


APP_NAME = "NOVA TUNE"
ACCENT = "#35BDEB"


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def format_bytes(value):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            return f"{value:.1f} {unit}"
        value /= 1024


class GlowMark(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(42, 42)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        grad = QLinearGradient(2, 2, 40, 40)
        grad.setColorAt(0, QColor("#67D8F5"))
        grad.setColorAt(1, QColor("#167FAE"))
        p.setBrush(QBrush(grad))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(2, 2, 38, 38, 13, 13)
        p.setPen(QPen(QColor("#FFFFFF"), 2.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawLine(24, 9, 15, 23)
        p.drawLine(15, 23, 22, 23)
        p.drawLine(22, 23, 17, 33)


class StatCard(QFrame):
    def __init__(self, title, value, detail, accent=ACCENT):
        super().__init__()
        self.setObjectName("statCard")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        top = QHBoxLayout()
        name = QLabel(title.upper())
        name.setObjectName("eyebrow")
        dot = QLabel("●")
        dot.setStyleSheet(f"color:{accent};")
        top.addWidget(name)
        top.addStretch()
        top.addWidget(dot)
        self.value = QLabel(value)
        self.value.setObjectName("statValue")
        self.detail = QLabel(detail)
        self.detail.setObjectName("muted")
        layout.addLayout(top)
        layout.addSpacing(7)
        layout.addWidget(self.value)
        layout.addWidget(self.detail)

    def update_value(self, value, detail=None):
        self.value.setText(value)
        if detail is not None:
            self.detail.setText(detail)


class NovaWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("●  NOVA TUNE  /  PC CONTROL CENTER")
        self.setMinimumSize(1040, 700)
        self.resize(1180, 780)
        self.setStyleSheet(STYLE)
        self.stats = {}
        self._apply_dark_titlebar()
        self._build_ui()
        self.refresh()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(1800)

    def _apply_dark_titlebar(self):
        """Ask Windows 10/11 to render the native title bar in dark mode."""
        if sys.platform != "win32":
            return
        try:
            hwnd = int(self.winId())
            value = ctypes.c_int(1)
            for attribute in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE
                result = ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value)
                )
                if result == 0:
                    break
        except Exception:
            pass

    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(238)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(20, 24, 20, 20)
        side.setSpacing(8)

        brand = QHBoxLayout()
        brand.addWidget(GlowMark())
        brand_text = QVBoxLayout()
        title = QLabel("NOVA TUNE")
        title.setObjectName("brand")
        subtitle = QLabel("PC CONTROL CENTER")
        subtitle.setObjectName("brandSub")
        brand_text.addWidget(title)
        brand_text.addWidget(subtitle)
        brand.addLayout(brand_text)
        brand.addStretch()
        side.addLayout(brand)
        side.addSpacing(34)

        self.stack = QStackedWidget()
        self.nav_buttons = []
        nav_items = [("⌂", "Overview"), ("✦", "Optimizer"), ("◈", "Cleanup"), ("▤", "Startup"), ("⌁", "Drag Edit"), ("ⓘ", "About")]
        for index, (symbol, name) in enumerate(nav_items):
            btn = QPushButton(f"  {symbol}     {name}")
            btn.setObjectName("navButton")
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked=False, i=index: self.navigate(i))
            side.addWidget(btn)
            self.nav_buttons.append(btn)
        self.nav_buttons[0].setChecked(True)
        side.addStretch()

        status = QFrame()
        status.setObjectName("statusPanel")
        sv = QVBoxLayout(status)
        sv.setContentsMargins(13, 13, 13, 13)
        admin = "Administrator" if is_admin() else "Standard user"
        self.admin_label = QLabel("●  " + admin)
        self.admin_label.setObjectName("statusText")
        self.version_label = QLabel("NOVA TUNE  •  v1.0.0")
        self.version_label.setObjectName("muted")
        sv.addWidget(self.admin_label)
        sv.addWidget(self.version_label)
        side.addWidget(status)
        outer.addWidget(sidebar)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(30, 26, 30, 26)
        content_layout.setSpacing(18)
        header = QHBoxLayout()
        self.page_title = QLabel("Overview")
        self.page_title.setObjectName("pageTitle")
        self.clock = QLabel("")
        self.clock.setObjectName("muted")
        header.addWidget(self.page_title)
        header.addStretch()
        header.addWidget(self.clock)
        content_layout.addLayout(header)

        self.pages = [
            self.make_overview(),
            self.make_optimizer(),
            self.make_cleanup(),
            self.make_startup(),
            self.make_drag_edit(),
            self.make_about(),
        ]
        for page in self.pages:
            self.stack.addWidget(page)
        content_layout.addWidget(self.stack)
        outer.addWidget(content, 1)

    def panel(self, title, description=None):
        frame = QFrame()
        frame.setObjectName("panel")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(10)
        heading = QLabel(title)
        heading.setObjectName("sectionTitle")
        layout.addWidget(heading)
        if description:
            desc = QLabel(description)
            desc.setObjectName("muted")
            desc.setWordWrap(True)
            layout.addWidget(desc)
        return frame, layout

    def make_overview(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)
        hero = QFrame()
        hero.setObjectName("hero")
        hv = QVBoxLayout(hero)
        hv.setContentsMargins(24, 22, 24, 22)
        tag = QLabel("YOUR PC. YOUR CONTROL.")
        tag.setObjectName("heroTag")
        headline = QLabel("Make your system\nfeel like new.")
        headline.setObjectName("heroTitle")
        desc = QLabel("Monitor your hardware, review startup apps and safely clear temporary files.")
        desc.setObjectName("heroDesc")
        desc.setWordWrap(True)
        hv.addWidget(tag)
        hv.addWidget(headline)
        hv.addWidget(desc)
        layout.addWidget(hero)

        grid = QGridLayout()
        grid.setSpacing(12)
        for i, (key, name, val, detail) in enumerate([
            ("cpu", "CPU load", "—", "Live utilization"),
            ("ram", "Memory", "—", "Used / total"),
            ("disk", "System drive", "—", "Free space"),
        ]):
            card = StatCard(name, val, detail)
            self.stats[key] = card
            grid.addWidget(card, 0, i)
        layout.addLayout(grid)

        panel, pv = self.panel("System snapshot", "A quick look at the Windows device running NOVA TUNE.")
        self.system_info = QLabel("")
        self.system_info.setObjectName("bodyText")
        self.system_info.setWordWrap(True)
        pv.addWidget(self.system_info)
        layout.addWidget(panel)
        layout.addStretch()
        return page

    def make_optimizer(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        panel, pv = self.panel("Optimization checklist", "Review these built-in Windows settings. NOVA TUNE does not silently change system or security settings.")
        items = [
            ("Restart after major updates", "A restart can finish updates and release resources."),
            ("Review background apps", "Disable only apps you recognize and do not need at startup."),
            ("Keep graphics drivers current", "Use your GPU manufacturer's official driver utility."),
            ("Check available storage", "Low disk space can affect updates and general responsiveness."),
            ("Use Windows security", "Keep Defender and Windows Update enabled."),
        ]
        for title, desc in items:
            row = QFrame()
            row.setObjectName("checkRow")
            rv = QVBoxLayout(row)
            rv.setContentsMargins(12, 10, 12, 10)
            t = QLabel("✧  " + title)
            t.setObjectName("rowTitle")
            d = QLabel(desc)
            d.setObjectName("muted")
            d.setWordWrap(True)
            rv.addWidget(t)
            rv.addWidget(d)
            pv.addWidget(row)
        layout.addWidget(panel)
        note, nv = self.panel("Safety first", "No registry cleaners, forced service disabling, anti-cheat changes, or one-click 'FPS boost' claims. Review every change in Windows before applying it.")
        layout.addWidget(note)
        layout.addStretch()
        return page

    def make_cleanup(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        panel, pv = self.panel("Temporary file cleanup", "Scans your current Windows user temp folder and can remove its contents. Files currently in use may be skipped.")
        self.temp_size = QLabel("Press Scan to estimate removable temporary files.")
        self.temp_size.setObjectName("bodyText")
        pv.addWidget(self.temp_size)
        buttons = QHBoxLayout()
        scan = QPushButton("Scan temporary files")
        scan.setObjectName("secondaryButton")
        scan.clicked.connect(self.scan_temp)
        clean = QPushButton("Clean selected location")
        clean.setObjectName("primaryButton")
        clean.clicked.connect(self.clean_temp)
        buttons.addWidget(scan)
        buttons.addWidget(clean)
        buttons.addStretch()
        pv.addLayout(buttons)
        layout.addWidget(panel)
        caution, cv = self.panel("What this does", "Only the current user's TEMP directory is targeted. Downloads, Documents, browser profiles, Windows system folders and Recycle Bin are not touched.")
        layout.addWidget(caution)
        layout.addStretch()
        return page

    def make_startup(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        panel, pv = self.panel("Startup apps", "Windows startup entries are shown as a read-only overview. Manage them in Windows Settings so you can review each app's publisher and impact.")
        self.startup_list = QListWidget()
        self.startup_list.setMinimumHeight(260)
        pv.addWidget(self.startup_list)
        refresh = QPushButton("Refresh startup list")
        refresh.setObjectName("secondaryButton")
        refresh.clicked.connect(self.load_startup)
        pv.addWidget(refresh, alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(panel)
        layout.addStretch()
        self.load_startup()
        return page

    def make_drag_edit(self):
        self.drag_edit = DragEditWidget()
        return self.drag_edit

    def make_about(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        panel, pv = self.panel("About NOVA TUNE", "A lightweight Windows control center focused on clarity, transparency and reversible decisions.")
        for line in [
            "Version 1.0.0",
            "Designed for Windows 10 and Windows 11",
            "Live hardware stats powered by psutil",
            "No telemetry, account, or network connection required",
            "Administrator access is not required for basic features",
        ]:
            label = QLabel("✦   " + line)
            label.setObjectName("bodyText")
            pv.addWidget(label)
        layout.addWidget(panel)
        layout.addStretch()
        return page

    def navigate(self, index):
        self.stack.setCurrentIndex(index)
        self.page_title.setText(["Overview", "Optimizer", "Cleanup", "Startup", "Drag Edit", "About"][index])
        for i, button in enumerate(self.nav_buttons):
            button.setChecked(i == index)
        if index == 3:
            self.load_startup()

    def refresh(self):
        try:
            cpu = psutil.cpu_percent(interval=None)
            mem = psutil.virtual_memory()
            root = Path(os.environ.get("SystemDrive", "C:") + "\\")
            disk = shutil.disk_usage(root)
            self.stats["cpu"].update_value(f"{cpu:.0f}%", "Current CPU utilization")
            self.stats["ram"].update_value(f"{mem.percent:.0f}%", f"{format_bytes(mem.used)} / {format_bytes(mem.total)}")
            self.stats["disk"].update_value(format_bytes(disk.free), f"Free on {root}")
            self.system_info.setText(
                f"Device: {platform.node()}\n"
                f"Operating system: {platform.system()} {platform.release()}\n"
                f"Processor: {platform.processor() or 'Not reported'}\n"
                f"Logical processors: {psutil.cpu_count(logical=True) or 'Unknown'}\n"
                f"Last refreshed: {datetime.now().strftime('%H:%M:%S')}"
            )
            self.clock.setText(datetime.now().strftime("%A  •  %H:%M:%S"))
        except Exception as exc:
            self.system_info.setText(f"Could not read all system information: {exc}")

    def closeEvent(self, event):
        if hasattr(self, "drag_edit"):
            self.drag_edit.shutdown()
        event.accept()

    def temp_path(self):
        return Path(os.environ.get("TEMP", str(Path.home() / "AppData/Local/Temp"))).resolve()

    def scan_temp(self):
        folder = self.temp_path()
        total = 0
        count = 0
        try:
            for item in folder.rglob("*"):
                try:
                    if item.is_file():
                        total += item.stat().st_size
                        count += 1
                except (OSError, PermissionError):
                    pass
            self.temp_size.setText(f"Found approximately {format_bytes(total)} across {count:,} files in:\n{folder}")
        except Exception as exc:
            self.temp_size.setText(f"Scan failed: {exc}")

    def clean_temp(self):
        folder = self.temp_path()
        answer = QMessageBox.question(
            self, "Confirm temporary file cleanup",
            f"Remove files and folders inside this location?\n\n{folder}\n\nFiles in use or inaccessible files will be skipped.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        removed = 0
        failed = 0
        try:
            for item in folder.iterdir():
                try:
                    if item.is_dir() and not item.is_symlink():
                        shutil.rmtree(item)
                    else:
                        item.unlink()
                    removed += 1
                except (OSError, PermissionError):
                    failed += 1
            QMessageBox.information(self, "Cleanup finished", f"Removed {removed} items. Skipped {failed} items.")
            self.scan_temp()
        except Exception as exc:
            QMessageBox.warning(self, "Cleanup error", str(exc))

    def load_startup(self):
        self.startup_list.clear()
        try:
            import winreg
            locations = [
                (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", "Current user"),
                (winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Run", "All users"),
            ]
            for hive, path, label in locations:
                try:
                    key = winreg.OpenKey(hive, path)
                    index = 0
                    while True:
                        try:
                            name, value, _ = winreg.EnumValue(key, index)
                            self.startup_list.addItem(QListWidgetItem(f"{label}  •  {name}\n{value}"))
                            index += 1
                        except OSError:
                            break
                    winreg.CloseKey(key)
                except OSError:
                    pass
            if self.startup_list.count() == 0:
                self.startup_list.addItem("No Run registry entries found.")
        except ImportError:
            self.startup_list.addItem("Startup registry details are available on Windows.")

STYLE = """
QMainWindow, QWidget { background:#101A2B; color:#F2F1FA; font-family:'Segoe UI'; font-size:13px; }
#sidebar { background:#111D30; border-right:1px solid #2B3C52; }
#brand { font-size:17px; font-weight:800; letter-spacing:1px; }
#brandSub, #eyebrow { color:#8AA2BA; font-size:9px; font-weight:700; letter-spacing:1.4px; }
#navButton { text-align:left; color:#9296AA; background:transparent; border:0; border-radius:9px; padding:13px 10px; font-size:13px; }
#navButton:hover { background:#20344C; color:#FFFFFF; }
#navButton:checked { background:#1D4058; color:#5DD4F4; font-weight:700; }
#statusPanel { background:#1A2A40; border:1px solid #30445C; border-radius:12px; }
#statusText { color:#5DD4F4; font-size:11px; font-weight:700; }
#pageTitle { font-size:25px; font-weight:750; }
#muted { color:#85899E; font-size:11px; }
#hero { border:1px solid #2C5870; border-radius:16px; background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #1D4058,stop:0.55 #1A2A40,stop:1 #171A27); }
#heroTag { color:#B6ADFF; font-size:10px; font-weight:800; letter-spacing:2px; }
#heroTitle { font-size:29px; font-weight:800; }
#heroDesc { color:#A7B9CC; font-size:12px; }
#statCard, #panel { background:#19283D; border:1px solid #2D4057; border-radius:13px; }
#statValue { font-size:27px; font-weight:750; }
#sectionTitle { font-size:16px; font-weight:700; }
#bodyText { color:#D0D1DE; font-size:12px; line-height:1.5; }
#checkRow { background:#1A1D2B; border:1px solid #30445C; border-radius:9px; }
#rowTitle { font-size:12px; font-weight:700; }
QListWidget { background:#10131E; border:1px solid #292D40; border-radius:9px; padding:8px; color:#D8D8E5; }
QListWidget::item { padding:9px; border-bottom:1px solid #242839; }
QPushButton { border-radius:9px; padding:11px 16px; font-weight:700; }
#primaryButton { background:#168DBA; color:white; border:1px solid #35BDEB; }
#primaryButton:hover { background:#28A9D6; }
#secondaryButton { background:#21364E; color:#D9D6FF; border:1px solid #36516C; }
#secondaryButton:hover { background:#2B4863; }
QMessageBox { background:#151824; }
QProgressBar { background:#293F56; border:0; border-radius:4px; height:7px; }
QProgressBar::chunk { background:#8B7CFF; border-radius:4px; }
"""

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    window = NovaWindow()
    window.show()
    sys.exit(app.exec())
