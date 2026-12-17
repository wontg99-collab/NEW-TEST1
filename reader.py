import math
import sys
from pathlib import Path

import pypdfium2 as pdf
from PySide6.QtCore import Qt, QTimer, QSize, QEvent
from PySide6.QtGui import QIcon, QPixmap, QImage, QPainter, QColor, QShortcut, QKeySequence
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
    QScrollArea, QFileDialog, QMessageBox, QInputDialog, QFrame, QStackedWidget,
)

ART = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 148 124">
<ellipse cx="74" cy="114" rx="53" ry="5" fill="#dce5f5"/>
<rect x="26" y="19" width="71" height="89" rx="7" fill="#99b4eb" transform="rotate(-13 62 63)"/>
<rect x="57" y="19" width="69" height="88" rx="7" fill="#5384df" transform="rotate(12 91 63)"/>
<path d="M44 6H92L114 28V102Q114 110 106 110H44Q36 110 36 102V14Q36 6 44 6Z" fill="#fff" stroke="#2557b8" stroke-width="3"/>
<path d="M92 6V23Q92 28 97 28H114" fill="#c4d7fc" stroke="#2557b8" stroke-width="3"/>
<path d="M51 41H91M51 52H79" stroke="#aec7f3" stroke-width="4" stroke-linecap="round"/>
<rect x="26" y="64" width="70" height="33" rx="6" fill="#2557b8"/>
<path d="M41 88V73H47C54 73 54 82 47 82H41M58 73V88H62C73 88 73 73 62 73ZM77 88V73H86M77 80H84" stroke="white" fill="none" stroke-width="3.1" stroke-linejoin="round"/>
<path d="M126 8v12m-6-6h12M8 64v8m-4-4h8" stroke="#6998ed" stroke-width="3" stroke-linecap="round"/>
</svg>"""
ICONS = {
    "open": "M2 19V5h7l3 3h9v3M2 19l3-8h17l-3 8Z",
    "prev": "M15 5l-7 7 7 7", "next": "M9 5l7 7-7 7",
    "minus": "M5 12h14", "plus": "M5 12h14M12 5v14",
    "fit": "M3 8V4h5m8 0h5v4m0 8v4h-5m-8 0H3v-4M8 8h8v8H8Z",
    "rotate": "M20 10A8.5 8.5 0 1 0 19 17M20 4v6h-6",
    "find": "M16 16l5 5M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0",
    "close": "M6 6l12 12M6 18L18 6",
}


def svg(source, width, height):
    pix = QPixmap(width * 2, height * 2)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    QSvgRenderer(source.encode()).render(painter)
    painter.end()
    pix.setDevicePixelRatio(2)
    return pix


def button(name, tip, slot, label=""):
    b = QPushButton(label)
    color = "#ffffff" if name == "open" else "#233954"
    path = ICONS[name]
    icon = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="{path}" fill="none" stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    b.setIcon(QIcon(svg(icon, 20, 20)))
    b.setIconSize(QSize(20, 20))
    b.setToolTip(tip)
    b.setAccessibleName(tip)
    b.setCursor(Qt.PointingHandCursor)
    b.clicked.connect(lambda: slot())
    if label:
        b.setObjectName("primary")
    else:
        b.setFixedSize(34, 34)
    return b


class Reader(QWidget):
    def __init__(self):
        super().__init__()
        self.doc = None
        self.page = None
        self.index = 0
        self.scale = None
        self.rotation = 0
        self.query = ""
        self.hits = []
        self.match = -1
        self.setWindowTitle("Wpdf  ·  PDF 리더")
        self.setWindowIcon(QIcon(svg(ART, 148, 124)))
        self.setAcceptDrops(True)
        self.setMinimumSize(710, 440)
        area = self.screen().availableGeometry()
        self.resize(min(1080, int(area.width() * .88)), min(840, int(area.height() * .88)))
        self.setStyleSheet("""
            QWidget {font: 10pt 'Malgun Gothic'; color:#192639; background:#f2f5fa;}
            #tools, #tools QLabel, #search, #search QLabel {background:white;}
            #tools, #search {border-bottom:1px solid #d9e0eb;}
            QPushButton {background:transparent; border:1px solid transparent; border-radius:6px;}
            QPushButton:hover {background:#e7eefe;}
            QPushButton:focus, QLineEdit:focus {border:1px solid #245abe;}
            QPushButton:pressed {background:#cfdeff;}
            QPushButton#primary {background:#2557b8; color:white; padding:7px 15px; font-weight:bold;}
            QPushButton#primary:hover {background:#194694;}
            QLineEdit {background:#fff; border:1px solid #cbd6e6; padding:5px; border-radius:5px;}
            QLabel#title {font: bold 19pt 'Malgun Gothic';}
            QLabel#hint {color:#4f6075;}
            QLabel#sheet {background:white; border:1px solid #d9e0eb;}
            QLabel#brand {font:bold 16pt 'Segoe UI';color:#173e88;}
            QScrollArea, QScrollArea > QWidget > QWidget {background:#e6ebf2;}
            QToolTip {background:white; color:#192639; padding:4px;}
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.tools = QWidget()
        self.tools.setObjectName("tools")
        bar = QHBoxLayout(self.tools)
        bar.setContentsMargins(16, 11, 16, 11)
        bar.setSpacing(5)
        brand = QLabel("Wpdf")
        brand.setObjectName("brand")
        bar.addWidget(brand)
        bar.addSpacing(9)
        bar.addWidget(button("open", "파일 열기  Ctrl+O", self.choose, " 열기"))
        bar.addStretch()
        self.prev = button("prev", "이전 페이지  PgUp", lambda: self.move(-1))
        self.next = button("next", "다음 페이지  PgDn", lambda: self.move(1))
        self.number = QLineEdit()
        self.number.setFixedWidth(54)
        self.number.setAlignment(Qt.AlignCenter)
        self.number.setAccessibleName("페이지 번호")
        self.number.returnPressed.connect(self.jump)
        self.count = QLabel()
        self.percent = QLabel()
        self.percent.setMinimumWidth(52)
        self.percent.setAlignment(Qt.AlignCenter)
        for w in (self.prev, self.number, self.count, self.next):
            bar.addWidget(w)
        bar.addSpacing(16)
        for w in (button("minus", "축소  Ctrl+-", lambda: self.zoom(.8)), self.percent,
                  button("plus", "확대  Ctrl++", lambda: self.zoom(1.25)),
                  button("fit", "한 페이지 맞춤  Ctrl+0", self.fit),
                  button("rotate", "시계 방향 회전  Ctrl+R", self.rotate)):
            bar.addWidget(w)
        bar.addStretch()
        bar.addWidget(button("find", "문서 검색  Ctrl+F", self.find))
        bar.addWidget(button("close", "문서 닫기  Ctrl+W", self.close_doc))
        layout.addWidget(self.tools)
        self.searchbar = QWidget()
        self.searchbar.setObjectName("search")
        row = QHBoxLayout(self.searchbar)
        row.setContentsMargins(16, 5, 16, 5)
        row.addStretch()
        self.field = QLineEdit()
        self.field.setPlaceholderText("문서에서 찾기")
        self.field.setFixedWidth(232)
        self.field.returnPressed.connect(self.search)
        self.field.textChanged.connect(self.reset_search)
        self.results = QLabel()
        for w in (self.field, self.results, button("prev", "이전 결과", lambda: self.search(-1)),
                  button("next", "다음 결과  Enter", self.search),
                  button("close", "검색 닫기  Esc", self.hide_search)):
            row.addWidget(w)
        layout.addWidget(self.searchbar)
        self.stack = QStackedWidget()
        layout.addWidget(self.stack)
        welcome = QWidget()
        center = QVBoxLayout(welcome)
        center.setSpacing(12)
        center.addStretch()
        icon = QLabel()
        icon.setPixmap(svg(ART, 148, 124))
        head = QLabel("Wpdf 리더")
        head.setObjectName("title")
        hint = QLabel("PDF 파일을 이 창에 끌어다 놓으세요.")
        hint.setObjectName("hint")
        for w in (icon, head, hint):
            center.addWidget(w, 0, Qt.AlignHCenter)
        center.addSpacing(10)
        pick = button("open", "PDF 열기", self.choose, " PDF 열기    Ctrl+O")
        pick.setFixedSize(205, 46)
        center.addWidget(pick, 0, Qt.AlignHCenter)
        center.addStretch()
        self.stack.addWidget(welcome)
        self.scroll = QScrollArea()
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setAlignment(Qt.AlignCenter)
        self.sheet = QLabel()
        self.sheet.setObjectName("sheet")
        self.scroll.setWidget(self.sheet)
        self.scroll.viewport().installEventFilter(self)
        self.stack.addWidget(self.scroll)
        self.resize_timer = QTimer(self, singleShot=True, interval=110)
        self.resize_timer.timeout.connect(self.render)
        self.scan = QTimer(self, interval=1)
        self.scan.timeout.connect(self.scan_page)
        self.close_doc()
        for key, func in {
            "Ctrl+O": self.choose, "Ctrl+W": self.close_doc, "Ctrl+0": self.fit,
            "Ctrl+=": lambda: self.zoom(1.25), "Ctrl++": lambda: self.zoom(1.25),
            "Ctrl+-": lambda: self.zoom(.8), "Ctrl+R": self.rotate,
            "Ctrl+F": self.find, "Escape": self.hide_search, "F3": self.search,
            "PgDown": lambda: self.move(1), "PgUp": lambda: self.move(-1),
            "Right": lambda: self.move(1), "Left": lambda: self.move(-1),
        }.items():
            QShortcut(QKeySequence(key), self, activated=func)

    def choose(self):
        path, _ = QFileDialog.getOpenFileName(self, "PDF 열기", "", "PDF 문서 (*.pdf)")
        if path:
            self.load(path)

    def load(self, path):
        password = None
        while True:
            try:
                doc = pdf.PdfDocument(path, password=password)
                if not len(doc):
                    doc.close()
                    raise ValueError("빈 문서")
                break
            except (pdf.PdfiumError, OSError, ValueError) as exc:
                if getattr(exc, "err_code", None) != pdf.raw.FPDF_ERR_PASSWORD:
                    QMessageBox.warning(self, "열기 실패", "PDF 파일을 열 수 없습니다. 파일을 확인해 주세요.")
                    return
                prompt = "문서 암호" if password is None else "암호가 맞지 않습니다. 다시 입력하세요."
                password, ok = QInputDialog.getText(self, "잠긴 PDF", prompt, QLineEdit.Password)
                if not ok:
                    return
        self.close_doc()
        self.doc = doc
        self.rotation = 0
        self.scale = None
        self.setWindowTitle(f"{Path(path).name}  —  Wpdf")
        self.count.setText(f"/  {len(doc)}")
        self.tools.show()
        self.stack.setCurrentIndex(1)
        self.scroll.setFocus()
        self.show_page(0)

    def close_doc(self):
        self.hide_search()
        self.resize_timer.stop()
        self.sheet.clear()
        if self.doc is not None:
            self.doc.close()
        self.doc = self.page = None
        self.stack.setCurrentIndex(0)
        self.tools.hide()
        self.setWindowTitle("Wpdf  ·  PDF 리더")

    def show_page(self, index):
        if self.doc is None or not 0 <= index < len(self.doc):
            return
        if self.page is not None:
            self.page.close()
        self.index = index
        self.page = None
        self.number.setText(str(index + 1))
        self.prev.setEnabled(index > 0)
        self.next.setEnabled(index + 1 < len(self.doc))
        try:
            self.page = self.doc[index]
            self.render()
        except pdf.PdfiumError:
            self.sheet.setText("페이지를 읽을 수 없습니다.")
            self.sheet.adjustSize()
        self.scroll.verticalScrollBar().setValue(0)
        hbar = self.scroll.horizontalScrollBar()
        hbar.setValue(hbar.maximum() // 2)

    def move(self, offset):
        self.show_page(self.index + offset)

    def jump(self):
        try:
            self.show_page(int(self.number.text()) - 1)
        except ValueError:
            pass
        self.number.setText(str(self.index + 1))
        self.scroll.setFocus()

    def render(self):
        if self.page is None:
            return
        try:
            w, h = self.page.get_size()
            if self.rotation % 180:
                w, h = h, w
            if not (w > 0 and h > 0):
                raise ValueError()
            size = self.scroll.maximumViewportSize()
            self.actual = self.scale or min((size.width()-28)/w, (size.height()-28)/h)
            # Bound the raster size even for very large drawings.
            dpr = self.devicePixelRatioF()
            limit = min(math.sqrt(16_000_000/(w*h)), 16000/max(w, h))
            self.actual = min(self.actual, limit)
            scale = min(self.actual * dpr, limit)
            bitmap = self.page.render(scale=scale, rotation=self.rotation, draw_annots=True)
            try:
                img = QImage(bitmap.buffer, bitmap.width, bitmap.height, bitmap.stride,
                             QImage.Format_BGR888).copy()
                if self.match >= 0 and self.hits[self.match][0] == self.index:
                    _, start, length = self.hits[self.match]
                    text = self.page.get_textpage()
                    try:
                        conv = bitmap.get_posconv(self.page)
                        rects = [text.get_rect(i) for i in range(text.count_rects(start, length))]
                        with QPainter(img) as painter:
                            for x, y, r, t in rects:
                                a, b = conv.to_bitmap(x, y)
                                c, d = conv.to_bitmap(r, t)
                                painter.fillRect(min(a,c), min(b,d), abs(c-a)+1, abs(d-b)+1,
                                                 QColor(255, 190, 0, 124))
                    finally:
                        text.close()
                img.setDevicePixelRatio(scale / self.actual)
            finally:
                bitmap.close()
            self.sheet.setPixmap(QPixmap.fromImage(img))
            self.sheet.resize(img.deviceIndependentSize().toSize() + QSize(2, 2))
            self.percent.setText(f"{round(self.actual*75)}%")
        except (pdf.PdfiumError, ValueError, OverflowError, MemoryError):
            self.sheet.setText("이 페이지를 표시할 수 없습니다.")
            self.sheet.adjustSize()

    def zoom(self, factor):
        if self.page is not None:
            self.scale = max(.01, min(self.actual * factor, max(8, self.actual)))
            self.render()

    def fit(self):
        self.scale = None
        self.render()

    def rotate(self):
        self.rotation = (self.rotation + 90) % 360
        self.render()

    def find(self):
        if self.doc is not None:
            self.searchbar.show()
            self.field.setFocus()
            self.field.selectAll()

    def reset_search(self):
        self.scan.stop()
        self.hits.clear()
        self.query = ""
        self.results.clear()
        if self.match >= 0:
            self.match = -1
            self.render()

    def hide_search(self):
        self.searchbar.hide()
        self.field.clear()
        self.reset_search()
        self.scroll.setFocus()

    def search(self, direction=1):
        query = self.field.text().strip()
        if self.doc is None or not query:
            return
        if query != self.query:
            self.query = query
            self.scan_index = 0
            self.results.setText("찾는 중…")
            self.scan.start()
        elif self.hits:
            self.match = (self.match + direction) % len(self.hits)
            self.show_hit()

    def scan_page(self):
        i = self.scan_index
        try:
            page = self.doc[i]
            try:
                text = page.get_textpage()
                finder = text.search(self.query)
                while hit := finder.get_next():
                    self.hits.append((i, *hit))
            finally:
                page.close()
        except pdf.PdfiumError:
            pass
        self.scan_index += 1
        if self.scan_index == len(self.doc):
            self.scan.stop()
        if self.hits:
            if self.match < 0:
                self.match = 0
                self.show_hit()
            self.results.setText(f"{self.match+1} / {len(self.hits)}" + (" …" if self.scan.isActive() else ""))
        elif not self.scan.isActive():
            self.results.setText("결과 없음")

    def show_hit(self):
        self.scale = None
        self.show_page(self.hits[self.match][0])
        self.results.setText(f"{self.match+1} / {len(self.hits)}")

    def eventFilter(self, obj, event):
        if obj is self.scroll.viewport() and self.page is not None:
            if event.type() == QEvent.Resize and self.scale is None:
                self.resize_timer.start()
            elif event.type() == QEvent.Wheel:
                delta = event.angleDelta().y()
                if event.modifiers() & Qt.ControlModifier and delta:
                    self.zoom(1.15 if delta > 0 else 1/1.15)
                    return True
                bar = self.scroll.verticalScrollBar()
                if delta < 0 and bar.value() == bar.maximum():
                    self.move(1)
                    return True
                if delta > 0 and bar.value() == 0 and self.index > 0:
                    self.move(-1)
                    bar.setValue(bar.maximum())
                    return True
        return super().eventFilter(obj, event)

    def dragEnterEvent(self, event):
        if self.dropped_file(event):
            event.acceptProposedAction()

    @staticmethod
    def dropped_file(event):
        return next((url.toLocalFile() for url in event.mimeData().urls()
                     if url.isLocalFile() and url.toLocalFile().lower().endswith(".pdf")), None)

    def dropEvent(self, event):
        path = self.dropped_file(event)
        if path:
            self.load(path)
            event.acceptProposedAction()

    def closeEvent(self, event):
        self.close_doc()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    reader = Reader()
    reader.show()
    if len(sys.argv) > 1:
        reader.load(sys.argv[1])
    sys.exit(app.exec())
