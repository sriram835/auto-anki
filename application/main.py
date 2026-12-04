import PyQt6
from PyQt6 import *
import math
import pyautogui as pag
import ctypes
from PyQt6.QtWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *
from socket import *
from pynput import keyboard
import mouse
from pathlib import Path
from datetime import datetime
import sys


pictures_folder = Path.home() / "Pictures"
anki_pic_folder = pictures_folder / "auto_anki_pictures"
anki_pic_folder.mkdir(parents=True, exist_ok=True)
new_img_path = None


class GUIManager(QObject):
    def __init__(self):
        super().__init__()

        self.menu = RadialMenu()
        self.notification = None
        self.selection_window = None
        self.web = Web()
        self.selected_deck = "Default"
        self.decks = []
        self.screenshot_window = None
        

        # Connect radial menu selection to controller
        self.menu.item_selected.connect(self.handle_selection)
        self.pressed_keys = set()

        
        self.keyboard = keyboard.Listener(
            on_press=self.on_key_press,
            on_release=self.on_key_release
        )
        self.keyboard.start()

    @pyqtSlot()
    def shutdown(self):
        self.keyboard.stop()
        self.keyboard.join(timeout=1)

        QApplication.quit()

    def on_key_press(self, key):
        self.pressed_keys.add(key)

        if (
            keyboard.Key.alt_l in self.pressed_keys
            and keyboard.KeyCode.from_char('q') in self.pressed_keys
        ):
            QMetaObject.invokeMethod(
                self,
                "shutdown",
                Qt.ConnectionType.QueuedConnection
            )

            return False


        if (
            keyboard.Key.alt_l in self.pressed_keys
            and keyboard.KeyCode.from_char('w') in self.pressed_keys
        ):
            QMetaObject.invokeMethod(
                self,
                "open_menu",
                Qt.ConnectionType.QueuedConnection
            )


        if (
            keyboard.Key.alt_l in self.pressed_keys
            and keyboard.KeyCode.from_char('e') in self.pressed_keys
        ):
            QTimer.singleShot(400, self.start_screen_capture_front)
            
        
        if (
            keyboard.Key.alt_l in self.pressed_keys
            and keyboard.KeyCode.from_char('r') in self.pressed_keys
        ):
            QTimer.singleShot(400, self.start_screen_capture_back)

        


    def on_key_release(self, key):
        self.pressed_keys.discard(key)

    def start_screen_capture_front(self):
        tracker = RegionScreenCapture()

        loop = QEventLoop()
        tracker.finished.connect(loop.quit)

        tracker.show()
        loop.exec()

        if new_img_path is None:
            self.notification = Notification("Image not added", 2000)
            self.notification.show()
            print("Add image failed")
            return

        reply = self.web.send_front_img(new_img_path)
        self.notification = Notification(reply, 1000)
        self.notification.show()


    def start_screen_capture_back(self):
        tracker = RegionScreenCapture()

        loop = QEventLoop()
        tracker.finished.connect(loop.quit)

        tracker.show()
        loop.exec()

        if new_img_path is None:
            self.notification = Notification("Image not added", 2000)
            self.notification.show()
            print("Add image failed")
            return

        reply = self.web.send_back_img(new_img_path)
        self.notification = Notification(reply, 1000)
        self.notification.show()


    @pyqtSlot()
    def open_menu(self):
        if self.menu.isVisible():
            return
        pos = pag.position()
        self.menu.set_pos(pos.x, pos.y)
        self.menu.show()
        self.menu.activateWindow()

    @pyqtSlot(str)
    def handle_selection(self, item):
        print("Selected:", item)
        self.menu.hide()

        if item == "Add card":
            reply = self.web.add_card()
            self.notification = Notification(reply)
            self.notification.show()


        elif item == "Add front text":

            text = self.open_text_input("Add Front Text")

            if text is not None:
                reply = self.web.send_front_text(text)

                self.notification = Notification(reply)
                self.notification.show()


        elif item == "Add back text":

            text = self.open_text_input("Add Back Text")

            if text is not None:
                reply = self.web.send_back_text(text)

                self.notification = Notification(reply)
                self.notification.show()


        elif item == "Add front img":
            QTimer.singleShot(400, self.start_screen_capture_front)

    
        elif item == "Add back img":
            QTimer.singleShot(400, self.start_screen_capture_back)

        elif item == "Clear":
            reply = self.web.send_clear()
            self.notification = Notification(reply)
            self.notification.show()

        elif item == "Select Deck":

            self.decks = self.web.get_decks()

            self.deck_selector = DeckSelector(self.decks)

            result = self.deck_selector.exec()

            print("Dialog result:", result)

            if result == QDialog.DialogCode.Accepted:

                deck_name = self.deck_selector.selected_deck

                #print("Sending deck:", deck_name)

                response = self.web.send_deck(deck_name)

                #print("Server response:", response)
                self.notification = Notification(response, 1000)
                self.notification.show()

    def open_text_input(self, title):
        dialog = TextInputDialog(title)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            return dialog.text

        return None


class Web:
    def __init__(self):
        self.port = 8920
        self.sock = socket(AF_INET,SOCK_DGRAM)
        self.addr = ("127.0.0.1",self.port)

    def send_front_img(self, image_path):
        data = None
        self.sock.sendto(b"ADD_FRONT_IMG", self.addr)
        self.sock.sendto(image_path.encode(), self.addr)
        data,_ = self.sock.recvfrom(1024)
        return data.decode()
        
    def send_back_img(self, image_path):
        data = None
        self.sock.sendto(b"ADD_BACK_IMG", self.addr)
        self.sock.sendto(image_path.encode(), self.addr)
        data,_ = self.sock.recvfrom(1024)
        return data.decode()
        
    def send_front_text(self, text):
        data = None
        self.sock.sendto(b"ADD_FRONT_TEXT", self.addr)
        self.sock.sendto(text.encode(), self.addr)
        data,_ = self.sock.recvfrom(1024)
        return data.decode()
        
    def send_back_text(self, text):
            data = None
            self.sock.sendto(b"ADD_BACK_TEXT", self.addr)
            self.sock.sendto(text.encode(), self.addr)
            data,_ = self.sock.recvfrom(1024)
            return data.decode()
            
    def send_clear(self):
        data = None
        self.sock.sendto(b"CLEAR", self.addr)
        data,_ = self.sock.recvfrom(1024)
        return data.decode()

    def add_card(self):
        data = None
        self.sock.sendto(b"ADD_CARD",self.addr)
        data, _ = self.sock.recvfrom(1024)
        return data.decode()

    def send_deck(self, deck_name):
        self.sock.sendto(b"SELECT_DECK", self.addr)
        self.sock.sendto(deck_name.encode(), self.addr)

        data, _ = self.sock.recvfrom(1024)
        return data.decode()
    
    def get_decks(self):
        self.sock.sendto(b"GET_DECKS", self.addr)
        data, _ = self.sock.recvfrom(65535)
        return data.decode().split("\n")



        
class RadialMenu(QWidget):
    item_selected = pyqtSignal(str)
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        

        user32 = ctypes.windll.user32

        # Get DPI
        dpi = user32.GetDpiForSystem()

        # Convert DPI to scaling percentage
        self.window_scaling = (dpi / 96)

        self.items = ["Add card", "Add front text", "Add front img", "Add back text", "Add back img", "Clear", "Select Deck", "Nothing"]
        self.selected_index = -1
        self.selected_item = None
        self.notification = None
        
        self.circle_x = 0
        self.circle_y = 0
        self.circle_width = 400
        self.circle_height = 400

        self.setMouseTracking(True)
        screen = QApplication.primaryScreen()
        geometry = screen.geometry()

        self.resize(geometry.width(), geometry.height())
        self.move(geometry.x(), geometry.y())


    def set_pos(self, x, y):
        x = x/self.window_scaling
        y = y/self.window_scaling
        self.circle_x = int(x - self.circle_width//2)
        self.circle_y = int(y - self.circle_height//2)
        

    def paintEvent(self, event):
        painter = QPainter(self)
        n = len(self.items)
        angle = 360/n

        for i in range(n):
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            
            
            # Set brush (fill color)
            """
            if i == self.selected_index:
                painter.setBrush(QColor(0,195,255))
            else:
                painter.setBrush(QColor(30,58,138))
            """
            
            painter.setBrush(QColor(0,0,0))

            # Set pen (border color)
            #painter.setPen(QPen(QColor(0, 0, 0), 2))

            if i == self.selected_index:
                painter.setPen(QPen(QColor(0,195,255),2))
            else:
                painter.setPen(QPen(QColor(30,58,138),2))


            start_angle = angle * i
            span_angle = angle

            painter.drawPie(
                self.circle_x, self.circle_y, self.circle_width, self.circle_height,
                int(start_angle * 16),
                int(span_angle * 16)
            )
            text = self.items[i]


            painter.save()

            # Circle properties
            cx, cy = self.circle_x + self.circle_width//2, self.circle_y + self.circle_height//2
            radius = int(self.circle_width//2*0.65)

            # Middle angle of the arc
            mid_angle = (angle*i + angle*(i+1))/2

            # Convert degrees to radians
            rad = math.radians(mid_angle)

            # Calculate text position
            x = cx + radius * math.cos(rad)
            y = cy - radius * math.sin(rad)

            # Move origin to calculated position
            painter.translate(x, y)

            # Rotate text
            if (i >= 0.25*n and i < 0.75*n):
                painter.rotate(-mid_angle+180)
            else:
                painter.rotate(-mid_angle)


            # Set brush (fill color)
            if i == self.selected_index:                    
                painter.setPen(QColor(30,58,138))

            else:        
                painter.setPen(QColor(0,195,255))

            text_rect = QRectF(-50, -15, 100, 30)
            fonts = QFontDatabase.families()

            """

            for font in fonts:
                print(font)
            """

            font = QFont("Rockwell", 11)
            font.setBold(False)
            painter.setFont(font)

            painter.drawText(
                text_rect,
                Qt.AlignmentFlag.AlignCenter,
                text
            )

            painter.restore()

        painter.end()



    def mouseMoveEvent(self, event):
        pos = event.position()

        # Mouse position relative to circle center
        dx = pos.x() - (self.circle_x + self.circle_width / 2)
        dy = pos.y() - (self.circle_y + self.circle_height / 2)

        # Calculate angle in degrees (0 to 360)
        angle = math.degrees(math.atan2(-dy, dx))
        angle = (angle + 360) % 360

        # Determine segment
        n = len(self.items)
        segment_angle = 360 / n

        index = int(angle // segment_angle)
        self.selected_index = index
        self.update()

    def mousePressEvent(self, event):

        if event.button() == Qt.MouseButton.LeftButton:

            if self.selected_index != -1:

                self.selected_item = self.items[self.selected_index]

                # Send selected item to GUIManager
                self.item_selected.emit(self.selected_item)

                # Close menu
                self.hide()


class TextInputDialog(QDialog):
    def __init__(self, title="Enter Text", parent=None):
        super().__init__(parent)

        self.setWindowTitle(title)
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.WindowStaysOnTopHint
        )

        self.setFixedSize(400, 300)

        self.text = None

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        # Text input
        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText("Enter your text here...")
        layout.addWidget(self.text_edit)

        # Buttons
        buttons = QHBoxLayout()

        submit_btn = QPushButton("Submit")
        cancel_btn = QPushButton("Cancel")

        buttons.addWidget(submit_btn)
        buttons.addWidget(cancel_btn)

        layout.addLayout(buttons)

        submit_btn.clicked.connect(self.submit_text)
        cancel_btn.clicked.connect(self.reject)

        self.setStyleSheet("""
            QDialog {
                background: #282828;
            }

            QTextEdit {
                background: #404040;
                color: white;
                border: 1px solid cyan;
                border-radius: 5px;
                padding: 8px;
                font-size: 14px;
            }

            QPushButton {
                background: #404040;
                color: white;
                padding: 8px;
                border: 1px solid cyan;
                border-radius: 5px;
            }

            QPushButton:hover {
                background: #0064C8;
            }
        """)

    def submit_text(self):
        self.text = self.text_edit.toPlainText()

        if self.text.strip():
            self.accept()


class Notification(QWidget):
    def __init__(self, message, duration=2000):
        super().__init__()

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        label = QLabel(message)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet("""
            QLabel {
                background-color: #282828;
                color: white;
                border: 1px solid cyan;
                border-radius: 10px;
                padding: 15px 25px;
                font-size: 15px;
            }
        """)

        layout = QVBoxLayout(self)
        layout.addWidget(label)

        self.adjustSize()

        # Center on primary screen
        screen = QApplication.primaryScreen().availableGeometry()
        self.move(
            screen.center().x() - self.width() // 2,
            screen.center().y() - self.height() // 2
        )

        # Automatically close
        QTimer.singleShot(duration, self.close)



class RegionScreenCapture(QWidget):
    finished = pyqtSignal()
    def __init__(self):
        super().__init__()
        self.painter_visible = True

        self.dpr = app.primaryScreen().devicePixelRatio()
        self.start = pag.position()

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )

        # Enable transparent window background
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self.move(
            round(self.start.x / self.dpr),
            round(self.start.y / self.dpr)
        )

        self.resize(10, 10)
        self.show()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_selection)
        self.timer.start(10)
        

    def paintEvent(self, event):

        if not self.painter_visible:
            return

        painter = QPainter(self)

        painter.setBrush(QColor(255, 255, 255, 40))
        painter.setPen(QPen(QColor(255, 255, 255, 255), 2))

        painter.drawRect(self.rect().adjusted(1, 1, -2, -2))

    def hide_painter(self):
        self.painter_visible = False
        self.update()


    def update_selection(self):

        current = pag.position()

        x1 = self.start.x / self.dpr
        y1 = self.start.y / self.dpr

        x2 = current.x / self.dpr
        y2 = current.y / self.dpr

        x = min(x1, x2)
        y = min(y1, y2)

        width = abs(x2 - x1)
        height = abs(y2 - y1)

        self.setGeometry(
            round(x),
            round(y),
            max(2, round(width)),
            max(2, round(height))
        )


        if mouse.is_pressed(button='left'):
            self.hide_painter()
            #print(f"Mouse is pressed")
            QTimer.singleShot(100, self.capture_screenshot)
            self.timer.stop()

        self.update()

    def capture_screenshot(self):
        global new_img_path

        # Reset previous image path
        new_img_path = None

        try:
            current = pag.position()

            capture_x = min(self.start.x, current.x)
            capture_y = min(self.start.y, current.y)

            capture_width = abs(current.x - self.start.x)
            capture_height = abs(current.y - self.start.y)

            # Reject very small selections
            if capture_width < 2 or capture_height < 2:
                return

            now = datetime.now()
            date_time = now.strftime("%Y-%m-%d %H-%M-%S")

            image_path = anki_pic_folder / f"{date_time}.png"

            pag.screenshot(
                region=(
                    capture_x,
                    capture_y,
                    capture_width,
                    capture_height
                )
            ).save(image_path)

            new_img_path = str(image_path)

        except (ValueError, OSError) as e:
            print(f"Screenshot capture failed: {e}")

        finally:
            self.close()

    def closeEvent(self, event):
        self.finished.emit()
        event.accept()




class DeckSelector(QDialog):
    def __init__(self, decks, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Select Anki Deck")
        self.setWindowFlags(
            Qt.WindowType.Dialog |
            Qt.WindowType.WindowStaysOnTopHint
        )

        self.setFixedSize(350, 180)
        self.selected_deck = None

        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        label = QLabel("Choose an Anki deck:")
        layout.addWidget(label)

        self.dropdown = QComboBox()
        self.dropdown.setMinimumHeight(40)
        self.dropdown.setMaxVisibleItems(15)
        self.dropdown.addItems(decks)
        layout.addWidget(self.dropdown)

        buttons = QHBoxLayout()

        select_btn = QPushButton("Select")
        cancel_btn = QPushButton("Cancel")

        buttons.addWidget(select_btn)
        buttons.addWidget(cancel_btn)

        layout.addLayout(buttons)

        select_btn.clicked.connect(self.select_deck)
        cancel_btn.clicked.connect(self.reject)

        self.setStyleSheet("""
            QDialog {
                background: #282828;
            }

            QLabel {
                color: white;
                font-size: 14px;
            }

            QComboBox {
                background: #404040;
                color: white;
                padding: 8px;
                border: 1px solid cyan;
                border-radius: 5px;
                font-size: 14px;
            }

            QComboBox::drop-down {
                border: none;
                width: 30px;
            }

            QComboBox QAbstractItemView {
                background: #303030;
                color: white;
                selection-background-color: #0064C8;
                selection-color: white;
                outline: none;
            }

            QPushButton {
                background: #404040;
                color: white;
                padding: 8px;
                border: 1px solid cyan;
                border-radius: 5px;
            }

            QPushButton:hover {
                background: #0064C8;
            }
        """)

    def select_deck(self):
        self.selected_deck = self.dropdown.currentText()

        if self.selected_deck:
            self.accept()


if __name__ == "__main__":

    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    controller = GUIManager()

    app.exec()