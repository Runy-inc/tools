import sys
import os

# ★動画再生をスムーズにするための設定（QApplicationの前に書くのがコツ）
os.environ["QTWEBENGINE_REMOTE_DEBUGGING"] = "9222"
# GPU（グラボ）を使って描画を速くする魔法の引数
sys.argv.append("--enable-gpu-rasterization")
sys.argv.append("--enable-native-gpu-memory-buffers")
sys.argv.append("--num-raster-threads=4")

from PyQt6.QtCore import *
from PyQt6.QtWidgets import *
from PyQt6.QtWebEngineWidgets import *
from PyQt6.QtWebEngineCore import *
from PyQt6.QtGui import QShortcut, QKeySequence

IPHONE_UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1"

class CustomWebPage(QWebEnginePage):
    def __init__(self, profile, parent=None, browser_window=None):
        super().__init__(profile, parent)
        self.browser_window = browser_window
        
        # 動画やプラグインの設定を有効化
        settings = self.settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture, False)
        settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptCanOpenWindows, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.Accelerated2dCanvasEnabled, True)

    def createWindow(self, _type):
        if self.browser_window:
            return self.browser_window.add_new_tab().page()
        return None

class MobileBrowser(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Z-Browser Speed-Master")
        self.setStyleSheet("""
            QMainWindow { background-color: #1a1a1a; }
            QToolBar { background: #252525; border-bottom: 1px solid #333; spacing: 5px; padding: 2px; }
            QTabWidget::pane { border: none; }
            QTabBar::tab { background: #2d2d2d; color: #aaa; padding: 5px 12px; border-top-left-radius: 6px; border-top-right-radius: 6px; min-width: 80px; font-size: 11px; }
            QTabBar::tab:selected { background: #3d3d3d; color: #00ffcc; border-bottom: 2px solid #00ffcc; }
            QLineEdit { background: #333; color: #eee; border: 1px solid #444; border-radius: 10px; padding: 2px 10px; }
            QPushButton { background: #333; color: white; border-radius: 5px; padding: 4px; min-width: 30px; font-weight: bold; }
            QPushButton:hover { background: #00ffcc; color: black; }
        """)
        
        # プロファイルの設定を強化
        self.profile = QWebEngineProfile("MyProfile", self)
        self.profile.setHttpUserAgent(IPHONE_UA)
        # キャッシュをメモリ上じゃなくディスクに保存して高速化
        self.profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.DiskHttpCache)
        self.profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.AllowPersistentCookies)

        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout(self.central_widget)
        self.layout.setContentsMargins(0,0,0,0)
        self.layout.setSpacing(0)

        # ツールバー
        self.toolbar = QWidget()
        self.toolbar.setFixedHeight(50)
        t_layout = QHBoxLayout(self.toolbar)
        self.back_btn = QPushButton("◀"); self.back_btn.clicked.connect(lambda: self.tabs.currentWidget().back())
        t_layout.addWidget(self.back_btn)
        self.fwd_btn = QPushButton("▶"); self.fwd_btn.clicked.connect(lambda: self.tabs.currentWidget().forward())
        t_layout.addWidget(self.fwd_btn)
        self.reload_btn = QPushButton("↻"); self.reload_btn.clicked.connect(lambda: self.tabs.currentWidget().reload())
        t_layout.addWidget(self.reload_btn)
        
        self.url_bar = QLineEdit()
        self.url_bar.returnPressed.connect(self.navigate_to_url)
        t_layout.addWidget(self.url_bar)

        self.trans_btn = QPushButton("文/A"); self.trans_btn.clicked.connect(self.translate_page)
        t_layout.addWidget(self.trans_btn)
        self.mode_btn = QPushButton("スマホ"); self.mode_btn.clicked.connect(self.toggle_mode)
        t_layout.addWidget(self.mode_btn)
        self.add_tab_btn = QPushButton("＋"); self.add_tab_btn.clicked.connect(lambda: self.add_new_tab(QUrl("https://www.google.com")))
        t_layout.addWidget(self.add_tab_btn)
        self.layout.addWidget(self.toolbar)

        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.layout.addWidget(self.tabs)

        self.shortcut_dev = QShortcut(QKeySequence("Ctrl+Shift+I"), self)
        self.shortcut_dev.activated.connect(self.toggle_inspector)
        self.inspector_window = None

        self.add_new_tab(QUrl("https://www.google.com"))
        self.showMaximized()
        self.is_mobile = False

    def add_new_tab(self, qurl=None):
        browser = QWebEngineView()
        page = CustomWebPage(self.profile, browser, browser_window=self)
        browser.setPage(page)
        if qurl: browser.setUrl(qurl)
        index = self.tabs.addTab(browser, "読み込み中...")
        self.tabs.setCurrentIndex(index)
        browser.titleChanged.connect(lambda title, i=index: self.tabs.setTabText(i, title[:10]))
        browser.urlChanged.connect(lambda q: self.url_bar.setText(q.toString()) if browser == self.tabs.currentWidget() else None)
        return browser

    def translate_page(self):
        current = self.tabs.currentWidget()
        if current:
            url = current.url().toString()
            if url.startswith("http"):
                current.setUrl(QUrl(f"https://translate.google.com/translate?sl=auto&tl=ja&u={url}"))

    def toggle_inspector(self):
        current = self.tabs.currentWidget()
        if not current: return
        if self.inspector_window is None or not self.inspector_window.isVisible():
            self.inspector_window = QMainWindow(self)
            self.inspector_window.resize(1000, 700)
            view = QWebEngineView()
            self.inspector_window.setCentralWidget(view)
            current.page().setDevToolsPage(view.page())
            self.inspector_window.show()
        else:
            current.page().setDevToolsPage(self.inspector_window.centralWidget().page())
            self.inspector_window.raise_()

    def toggle_mode(self):
        if self.is_mobile: self.showMaximized(); self.is_mobile = False
        else: self.showNormal(); self.resize(450, 850); self.is_mobile = True

    def navigate_to_url(self):
        u = self.url_bar.text()
        if not u.startswith("http"): u = "https://" + u
        self.tabs.currentWidget().setUrl(QUrl(u))

    def close_tab(self, i):
        if self.tabs.count() > 1: self.tabs.removeTab(i)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MobileBrowser()
    window.show()
    sys.exit(app.exec())