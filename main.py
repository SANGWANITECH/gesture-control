import sys
import os
import json

os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = "/usr/lib/x86_64-linux-gnu/qt5/plugins/platforms"
os.environ["PYALSA_DEBUG"] = "0"

from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QPalette, QColor

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config", "settings.json")

DEFAULT_CONFIG = {
    "pinch_threshold": 42,
    "double_click_hold": 0.8,
    "scroll_speed": 5,
    "cursor_speed": 1.0,
    "margin": 80,
    "smooth_buffer": 8,
    "show_camera": True,
    "sound_feedback": False,
    "start_on_boot": False,
    "calibrated": False
}

def load_config():
    try:
        with open(CONFIG_PATH, "r") as f:
            data = json.load(f)
            for k, v in DEFAULT_CONFIG.items():
                if k not in data:
                    data[k] = v
            return data
    except Exception:
        return DEFAULT_CONFIG.copy()

def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    palette = QPalette()
    palette.setColor(QPalette.Window,      QColor("#0B1120"))
    palette.setColor(QPalette.WindowText,  QColor("#F8FAFC"))
    palette.setColor(QPalette.Base,        QColor("#111827"))
    palette.setColor(QPalette.Text,        QColor("#F8FAFC"))
    palette.setColor(QPalette.Button,      QColor("#1A2234"))
    palette.setColor(QPalette.ButtonText,  QColor("#F8FAFC"))
    app.setPalette(palette)

    config = load_config()

    from gui.dashboard import Dashboard
    window = Dashboard(config, CONFIG_PATH)
    window.show()

    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
