"""Görünüm: renkler, yazı tipi, bina kesiti, arka plan işleri."""
from pathlib import Path

import shiboken6
from PySide6.QtCore import QObject, QPointF, QRectF, QRunnable, Qt, QThreadPool, Signal
from PySide6.QtGui import QBrush, QColor, QFontDatabase, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from .api import ApiHata

MUREKKEP, TURUNCU, SOLUK, KIRMIZI, YESIL, CIZGI = "#16202B", "#FF5A1F", "#55616B", "#AB2018", "#17693F", "#D3D9DE"
OK_RESMI = (Path(__file__).parent / "ok.png").as_posix()
STIL = f"""
* {{ font-family: Barlow; font-size: 15px; color: {MUREKKEP}; }}
QMainWindow, QDialog, #zemin, QScrollArea {{ background: #E9ECEE; border: 0; }}
#kart {{ background: white; border-radius: 8px; }} #kart QLabel, QDialog QLabel {{ background: transparent; }}
#yan {{ background: {MUREKKEP}; }} #yan QPushButton {{ color: #C9D2DA; background: transparent; border: 0; border-left: 3px solid transparent; text-align: left; padding: 11px 14px; font-weight: 600; }}
#yan QPushButton:hover {{ background: #26313D; color: white; }} #yan QPushButton:checked {{ background: #2F3A46; color: white; border-left: 3px solid {TURUNCU}; }}
#logo {{ color: white; font-family: 'Barlow Condensed'; font-size: 25px; font-weight: 600; padding: 6px 10px 16px; }}
#h1 {{ font-family: 'Barlow Condensed'; font-size: 36px; font-weight: 600; }} #h2 {{ font-family: 'Barlow Condensed'; font-size: 23px; font-weight: 600; }}
#buyuk {{ font-family: 'Barlow Condensed'; font-size: 52px; font-weight: 600; }} #orta {{ font-family: 'Barlow Condensed'; font-size: 26px; font-weight: 600; }}
#soluk {{ color: {SOLUK}; }} #hata {{ background: #F5DEDC; color: {KIRMIZI}; border-radius: 6px; padding: 9px; }} #bilgi {{ background: #F4F6F7; border-radius: 6px; padding: 9px; }}
QPushButton {{ background: white; border: 1px solid {CIZGI}; border-radius: 6px; padding: 9px 16px; font-weight: 600; }} QPushButton:hover {{ border-color: {SOLUK}; }}
QPushButton:focus {{ border: 2px solid {TURUNCU}; padding: 8px 15px; }} QPushButton:disabled {{ color: #98A2AB; }}
QPushButton#ana {{ background: {TURUNCU}; border-color: {TURUNCU}; }} QPushButton#ana:hover {{ background: #FF6F3B; }} QPushButton#ana:focus {{ border: 2px solid {MUREKKEP}; }} QPushButton#ana:disabled {{ background: #F3B8A2; border-color: #F3B8A2; }}
QPushButton#insaat {{ text-align: left; background: white; border: 0; border-radius: 8px; }}
QLineEdit, QComboBox, QDateEdit, QPlainTextEdit {{ background: white; border: 1px solid #8A969F; border-radius: 6px; padding: 8px 10px; selection-background-color: {TURUNCU}; }}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QPlainTextEdit:focus {{ border: 2px solid {TURUNCU}; padding: 7px 9px; }}
QComboBox::drop-down, QDateEdit::drop-down {{ border: 0; width: 28px; }} QComboBox::down-arrow, QDateEdit::down-arrow {{ image: url("{OK_RESMI}"); width: 12px; height: 12px; }} QComboBox QAbstractItemView {{ background: white; selection-background-color: #FFE3D8; selection-color: {MUREKKEP}; }}
QTableWidget {{ background: white; border: 0; gridline-color: {CIZGI}; alternate-background-color: #F7F9FA; selection-background-color: #FFE3D8; selection-color: {MUREKKEP}; }}
QTableWidget::item {{ padding: 0 7px; }}
QHeaderView::section {{ background: white; color: {SOLUK}; border: 0; border-bottom: 2px solid {CIZGI}; padding: 7px; font-weight: 600; }}
QTabWidget::pane {{ border: 0; }} QTabBar::tab {{ background: transparent; color: {SOLUK}; padding: 9px 16px; font-weight: 600; border-bottom: 3px solid transparent; }} QTabBar::tab:selected {{ color: {MUREKKEP}; border-bottom: 3px solid {TURUNCU}; }}
QScrollBar:vertical {{ background: transparent; width: 11px; margin: 0; }} QScrollBar::handle:vertical {{ background: #B4BDC5; border-radius: 4px; min-height: 36px; margin: 0 1px 0 2px; }} QScrollBar::handle:vertical:hover {{ background: {SOLUK}; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ height: 0; width: 0; background: transparent; }}
QMenu {{ background: white; border: 1px solid {CIZGI}; padding: 5px; }} QMenu::item {{ padding: 8px 22px; border-radius: 4px; }} QMenu::item:selected {{ background: #FFE3D8; }}
QStatusBar {{ background: {MUREKKEP}; }} QStatusBar QLabel {{ color: white; }} QToolTip {{ background: {MUREKKEP}; color: white; border: 0; padding: 5px; }}
"""


def yazi_tipi():
    for f in (Path(__file__).parent / "font").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(f))


def simge() -> QIcon:
    p = QPixmap(64, 64)
    p.fill(QColor(MUREKKEP))
    c = QPainter(p)
    for r, y, h in (("#9BA5AD", 41, 7), ("#FFFFFF", 30, 9), (TURUNCU, 15, 13)):
        c.fillRect(16, y, 32, h, QColor(r))
    c.fillRect(10, 50, 44, 3, QColor("white"))
    c.end()
    return QIcon(p)


class _Haber(QObject):
    oldu = Signal(object)
    hata = Signal(object)


class _Is(QRunnable):
    def __init__(self, f):
        super().__init__()
        self.f, self.haber = f, _Haber()

    def run(self):
        try:
            s = self.f()
        except ApiHata as h:
            self.haber.hata.emit(h)
        except Exception as h:  # arka plan işinde beklenmeyen hata sessizce kaybolmasın
            self.haber.hata.emit(ApiHata(0, f"Beklenmeyen hata: {h}"))
        else:
            self.haber.oldu.emit(s)


_isler: set = set()


def calis(sahip: QWidget, f, oldu, hata):
    """İnternet işini arka planda yapar; pencere donmaz. Sahibi kapandıysa sonuç atılır."""
    i = _Is(f)
    i.setAutoDelete(False)
    _isler.add(i)

    def bitir(g):
        def ic(s):
            _isler.discard(i)
            if shiboken6.isValid(sahip):
                g(s)
        return ic
    i.haber.oldu.connect(bitir(oldu), Qt.ConnectionType.QueuedConnection)
    i.haber.hata.connect(bitir(hata), Qt.ConnectionType.QueuedConnection)
    QThreadPool.globalInstance().start(i)


def etiket(yazi="", ad="", renk="") -> QLabel:
    e = QLabel(yazi)
    e.setTextFormat(Qt.TextFormat.PlainText)
    if ad in ("hata", "bilgi") or (ad == "soluk" and len(yazi) > 70):
        e.setWordWrap(True)
        e.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
    if ad:
        e.setObjectName(ad)
    if renk:
        e.setStyleSheet(f"color: {renk}")
    return e


def dugme(yazi, yap, ad="") -> QPushButton:
    d = QPushButton(yazi)
    d.setCursor(Qt.CursorShape.PointingHandCursor)
    d.clicked.connect(lambda *_: yap())
    if ad:
        d.setObjectName(ad)
    return d


def kart(*icerik, yatay=False) -> QFrame:
    k = QFrame()
    k.setObjectName("kart")
    y = (QHBoxLayout if yatay else QVBoxLayout)(k)
    y.setContentsMargins(20, 18, 20, 18)
    y.setSpacing(10)
    for w in icerik:
        y.addWidget(w) if isinstance(w, QWidget) else y.addLayout(w)
    return k


def bilgi(ad: str, deger: str, renk="", buyuk=False) -> QVBoxLayout:
    y = QVBoxLayout()
    y.setSpacing(0)
    y.addWidget(etiket(ad, "soluk"))
    y.addWidget(etiket(deger, "buyuk" if buyuk else "orta", renk))
    return y


def satir(*icerik, bosluk=True) -> QHBoxLayout:
    y = QHBoxLayout()
    y.setSpacing(10)
    for w in icerik:
        y.addWidget(w) if isinstance(w, QWidget) else y.addLayout(w)
    if bosluk:
        y.addStretch()
    return y


class Tablo(QTableWidget):
    """Satır başına bir kayıt tutan salt okunur tablo. sag: sağa yaslanan sütunlar."""

    def __init__(self, basliklar, sag=(), esnek=1):
        super().__init__(0, len(basliklar))
        self.setHorizontalHeaderLabels(basliklar)
        self.sag, self.kayitlar = set(sag), []
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(38)
        self.setShowGrid(False)
        self.setAlternatingRowColors(True)
        self.setSelectionBehavior(self.SelectionBehavior.SelectRows)
        self.setSelectionMode(self.SelectionMode.SingleSelection)
        self.setEditTriggers(self.EditTrigger.NoEditTriggers)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.horizontalHeader().setHighlightSections(False)
        self.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.horizontalHeader().setSectionResizeMode(self.horizontalHeader().ResizeMode.ResizeToContents)
        self.horizontalHeader().setSectionResizeMode(esnek, self.horizontalHeader().ResizeMode.Stretch)
        for i in sag:
            self.horizontalHeaderItem(i).setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

    def doldur(self, kayitlar, satir_yap):
        self.kayitlar = list(kayitlar)
        self.setRowCount(len(self.kayitlar))
        for i, k in enumerate(self.kayitlar):
            for j, v in enumerate(satir_yap(k)):
                renk = None
                if isinstance(v, tuple):
                    v, renk = v
                h = QTableWidgetItem(v)
                h.setToolTip(v)
                if j in self.sag:
                    h.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if renk:
                    h.setForeground(QBrush(QColor(renk)))
                self.setItem(i, j, h)

    def secili(self):
        i = self.currentRow()
        return self.kayitlar[i] if 0 <= i < len(self.kayitlar) and self.selectedItems() else None


class Kesit(QWidget):
    """İnşaatın bina kesiti: her kat bir harcama kalemi, kesikli çizgi bütçe."""

    def __init__(self, katlar, butce, genislik=210):
        super().__init__()
        self.katlar, self.butce = katlar, butce  # katlar: [(ad, renk, kuruş)]
        self.setFixedSize(genislik, round(genislik * 1.25))
        toplam = sum(k[2] for k in katlar)
        self.setAccessibleName(f"Harcama {toplam / 100:.0f} TL, bütçe {butce / 100:.0f} TL")

    def paintEvent(self, _):
        c = QPainter(self)
        c.setRenderHint(QPainter.RenderHint.Antialiasing)
        c.scale(self.width() / 200, self.width() / 200)
        toplam = sum(k[2] for k in self.katlar)
        tepe = max(toplam, self.butce, 1)
        olcek = 212 * (1 if self.butce else .82)
        y = 232.0
        for _, renk, tutar in self.katlar:
            h = tutar / tepe * olcek
            y -= h
            c.fillRect(QRectF(28, y, 144, max(h - 1.5, .8)), QColor(renk))
            if h >= 20:
                for p in range(4):
                    c.fillRect(QRectF(43 + p * 32, y + h / 2 - min(h * .26, 11), 18, min(h * .52, 22)), QColor(255, 255, 255, 72))
        if self.butce:
            by = 232 - self.butce / tepe * olcek
            k = QPen(QColor(KIRMIZI if toplam > self.butce else SOLUK), 2)
            k.setDashPattern([3.5, 2.5])
            c.setPen(k)
            c.drawPolyline([QPointF(19, 232), QPointF(19, by), QPointF(181, by), QPointF(181, 232)])
        c.setPen(QPen(QColor(MUREKKEP), 4))
        c.drawLine(6, 234, 194, 234)
        c.setPen(QPen(QColor(22, 32, 43, 128), 1.5))
        for x in range(14, 165, 30):
            c.drawLine(x + 12, 237, x + 3, 246)


