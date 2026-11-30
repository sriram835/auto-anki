
import aqt
from aqt import mw
from aqt.qt import *
from socket import *
import threading


class AnkiManager:
    def __init__(self):
        self.deck_id = None
        self.front = []
        self.back = []

    def get_decks(self):
        return list(mw.col.decks.all_names_and_ids())

    def set_deck(self, deck_name):
        deck_id = mw.col.decks.id(deck_name)
        self.deck_id = deck_id
        return True

    def add_card(self):
        if not self.front or not self.back:
            return False

        note = mw.col.newNote()

        for content, note_type in self.front:
            if note_type == "TEXT":
                note["Front"] += f"{content}<br>"

            elif note_type == "IMAGE":
                image_name = mw.col.media.add_file(content)
                note["Front"] += f'<img src="{image_name}"><br>'

        for content, note_type in self.back:
            if note_type == "TEXT":
                note["Back"] += f"{content}<br>"

            elif note_type == "IMAGE":
                image_name = mw.col.media.add_file(content)
                note["Back"] += f'<img src="{image_name}"><br>'

        if self.deck_id is None:
            self.set_deck("Default")

        mw.col.add_note(note, self.deck_id)

        self.clear()
        return True

    def add_front(self, content, note_type):
        self.front.append((content, note_type))

    def add_back(self, content, note_type):
        self.back.append((content, note_type))

    def clear(self):
        self.front.clear()
        self.back.clear()


class AnkiUDPServer(QObject):

    # Signals are delivered to the receiver's Qt thread.
    command_received = pyqtSignal(str, str, object)

    def __init__(self, manager):
        super().__init__(mw)

        self.manager = manager
        self.port = 8920

        self.sock = socket(AF_INET, SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", self.port))

        self.running = True

        # Connect signal to slot using queued delivery.
        self.command_received.connect(
            self.execute_command,
            Qt.ConnectionType.QueuedConnection
        )

        self.thread = threading.Thread(
            target=self.listen,
            daemon=True
        )
        self.thread.start()

    def listen(self):
        while self.running:
            try:
                data, client_addr = self.sock.recvfrom(65535)
                command = data.decode()

                payload = ""

                # Commands requiring a second UDP packet.
                if command in (
                    "ADD_FRONT_TEXT",
                    "ADD_BACK_TEXT",
                    "ADD_FRONT_IMG",
                    "ADD_BACK_IMG",
                    "SELECT_DECK"
                ):
                    data, _ = self.sock.recvfrom(65535)
                    payload = data.decode()

                # Emit signal instead of invokeMethod.
                self.command_received.emit(
                    command,
                    payload,
                    client_addr
                )

            except OSError:
                break

            except Exception as e:
                print("UDP listener error:", e)

    @pyqtSlot(str, str, object)
    def execute_command(self, command, payload, client_addr):

        try:
            if command == "GET_DECKS":

                decks = mw.col.decks.all_names()
                response = "\n".join(decks)

            elif command == "SELECT_DECK":

                self.manager.set_deck(payload)
                response = "DECK_SELECTED"

            elif command == "ADD_FRONT_TEXT":

                self.manager.add_front(payload, "TEXT")
                response = "FRONT_TEXT_ADDED"

            elif command == "ADD_BACK_TEXT":

                self.manager.add_back(payload, "TEXT")
                response = "BACK_TEXT_ADDED"

            elif command == "ADD_FRONT_IMG":

                self.manager.add_front(payload, "IMAGE")
                response = "FRONT_IMAGE_ADDED"

            elif command == "ADD_BACK_IMG":

                self.manager.add_back(payload, "IMAGE")
                response = "BACK_IMAGE_ADDED"

            elif command == "ADD_CARD":

                result = self.manager.add_card()
                response = "CARD_ADDED" if result else "CARD_FAILED"

            elif command == "CLEAR":

                self.manager.clear()
                response = "CLEARED"

            else:
                response = "UNKNOWN_COMMAND"

        except Exception as e:
            response = f"ERROR: {str(e)}"
            print("Command execution error:", e)

        # Send response to the original client.
        try:
            self.sock.sendto(
                response.encode(),
                client_addr
            )
        except OSError as e:
            print("UDP response error:", e)

    def stop(self):
        self.running = False
        self.sock.close()



manager = AnkiManager()
server = AnkiUDPServer(manager)
