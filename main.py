import sys
import requests
import uuid
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QTextEdit, QLineEdit, QPushButton,
                             QLabel, QStatusBar, QScrollArea, QFrame)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QTextCursor
from requests.packages.urllib3.exceptions import InsecureRequestWarning

# Отключаем предупреждения SSL
requests.packages.urllib3.disable_warnings(InsecureRequestWarning)

# --- ВАШИ ДАННЫЕ ---
AUTH_KEY = ""
URL_GET_TOKEN = ""
URL_CHAT_COMPLETION = ""


class WorkerThread(QThread):
    """Поток для выполнения API запросов"""
    response_received = pyqtSignal(str, bool)  # signal: (message, is_error)
    token_received = pyqtSignal(str)

    def __init__(self, auth_key, message=None, get_token=False):
        super().__init__()
        self.auth_key = auth_key
        self.message = message
        self.get_token = get_token

    def run(self):
        if self.get_token:
            token = self.get_access_token()
            self.token_received.emit(token)
        else:
            response = self.send_message()
            self.response_received.emit(response, response is None)

    def get_access_token(self):
        """Получение токена доступа"""
        rq_uid = str(uuid.uuid4())
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
            "RqUID": rq_uid,
            "Authorization": f"Basic {self.auth_key}"
        }
        payload = {"scope": "GIGACHAT_API_PERS"}

        try:
            response = requests.post(URL_GET_TOKEN, headers=headers,
                                     data=payload, verify=False)
            response.raise_for_status()
            return response.json()['access_token']
        except Exception as e:
            return None

    def send_message(self):
        """Отправка сообщения"""
        if not self.message or not hasattr(self, 'access_token'):
            return None

        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": f"Bearer {self.access_token}"
        }

        payload = {
            "model": "GigaChat",
            "messages": [
                {
                    "role": "system",
                    "content": "Ты полезный ассистент, который дает четкие и лаконичные ответы."
                },
                {
                    "role": "user",
                    "content": self.message
                }
            ],
            "temperature": 0.7,
            "max_tokens": 1024
        }

        try:
            response = requests.post(URL_CHAT_COMPLETION, headers=headers,
                                     json=payload, verify=False)
            response.raise_for_status()
            return response.json()['choices'][0]['message']['content']
        except Exception as e:
            return None


class ChatMessageWidget(QWidget):
    """Виджет для отображения сообщения"""

    def __init__(self, message, is_user=False):
        super().__init__()
        self.setup_ui(message, is_user)

    def setup_ui(self, message, is_user):
        layout = QHBoxLayout()
        layout.setContentsMargins(10, 5, 10, 5)

        frame = QFrame()
        frame.setStyleSheet("""
            QFrame {
                background-color: %s;
                border-radius: 15px;
                padding: 10px;
                border: 1px solid #ddd;
            }
        """ % ("#e3f2fd" if not is_user else "#d1ecf1"))

        frame_layout = QVBoxLayout(frame)

        label = QLabel(message)
        label.setWordWrap(True)
        label.setStyleSheet("""
            QLabel {
                color: #333;
                font-size: 12px;
                padding: 5px;
            }
        """)

        frame_layout.addWidget(label)
        layout.addWidget(frame)

        if is_user:
            layout.setAlignment(Qt.AlignRight)
        else:
            layout.setAlignment(Qt.AlignLeft)

        self.setLayout(layout)


class GigaChatApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.access_token = None
        self.setup_ui()
        self.get_token()

    def setup_ui(self):
        """Настройка интерфейса"""
        self.setWindowTitle("🤖 GigaChat Client")
        self.setGeometry(100, 100, 800, 600)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout(central_widget)

        # Заголовок
        title_label = QLabel("💬 Чат с GigaChat")
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("""
            QLabel {
                font-size: 18px;
                font-weight: bold;
                color: #2c3e50;
                padding: 10px;
                background-color: #ecf0f1;
                border-radius: 5px;
            }
        """)
        layout.addWidget(title_label)

        # Область чата
        self.chat_scroll = QScrollArea()
        self.chat_scroll.setWidgetResizable(True)
        self.chat_scroll.setStyleSheet("""
            QScrollArea {
                border: 1px solid #bdc3c7;
                border-radius: 5px;
                background-color: #f8f9fa;
            }
        """)

        self.chat_widget = QWidget()
        self.chat_layout = QVBoxLayout(self.chat_widget)
        self.chat_layout.setAlignment(Qt.AlignTop)
        self.chat_scroll.setWidget(self.chat_widget)
        layout.addWidget(self.chat_scroll)

        # Панель ввода
        input_widget = QWidget()
        input_layout = QHBoxLayout(input_widget)

        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("Введите ваш вопрос...")
        self.input_field.setStyleSheet("""
            QLineEdit {
                padding: 10px;
                border: 2px solid #3498db;
                border-radius: 20px;
                font-size: 12px;
            }
            QLineEdit:focus {
                border-color: #2980b9;
            }
        """)
        self.input_field.returnPressed.connect(self.send_message)

        self.send_button = QPushButton("📤 Отправить")
        self.send_button.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 20px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QPushButton:disabled {
                background-color: #bdc3c7;
            }
        """)
        self.send_button.clicked.connect(self.send_message)

        input_layout.addWidget(self.input_field)
        input_layout.addWidget(self.send_button)
        layout.addWidget(input_widget)

        # Кнопки управления
        control_widget = QWidget()
        control_layout = QHBoxLayout(control_widget)

        self.clear_button = QPushButton("🗑️ Очистить чат")
        self.clear_button.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                border: none;
                padding: 8px 15px;
                border-radius: 15px;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """)
        self.clear_button.clicked.connect(self.clear_chat)

        self.token_button = QPushButton("🔑 Обновить токен")
        self.token_button.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                border: none;
                padding: 8px 15px;
                border-radius: 15px;
            }
            QPushButton:hover {
                background-color: #229954;
            }
        """)
        self.token_button.clicked.connect(self.get_token)

        control_layout.addWidget(self.clear_button)
        control_layout.addWidget(self.token_button)
        layout.addWidget(control_widget)

        # Статус бар
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Готов к работе")

    def get_token(self):
        """Получение токена доступа"""
        self.status_bar.showMessage("🔑 Получение токена...")
        self.set_buttons_enabled(False)

        self.worker = WorkerThread(AUTH_KEY, get_token=True)
        self.worker.token_received.connect(self.handle_token_response)
        self.worker.start()

    def handle_token_response(self, token):
        """Обработка ответа с токеном"""
        if token:
            self.access_token = token
            self.status_bar.showMessage("✅ Токен получен! Можете общаться")
            self.add_message("Система", "Токен успешно получен! Задавайте вопросы.", False)
        else:
            self.status_bar.showMessage("❌ Ошибка получения токена")
            self.add_message("Система", "Ошибка получения токена. Попробуйте обновить.", False)

        self.set_buttons_enabled(True)

    def send_message(self):
        """Отправка сообщения"""
        message = self.input_field.text().strip()
        if not message:
            return

        self.input_field.clear()
        self.add_message("Вы", message, True)
        self.set_buttons_enabled(False)
        self.status_bar.showMessage("⏳ GigaChat думает...")

        self.worker = WorkerThread(AUTH_KEY, message=message)
        self.worker.access_token = self.access_token
        self.worker.response_received.connect(self.handle_chat_response)
        self.worker.start()

    def handle_chat_response(self, response, is_error):
        """Обработка ответа от чата"""
        if is_error or not response:
            self.add_message("GigaChat", "❌ Ошибка при получении ответа", False)
            self.status_bar.showMessage("❌ Ошибка соединения")
        else:
            self.add_message("GigaChat", response, False)
            self.status_bar.showMessage("✅ Ответ получен")

        self.set_buttons_enabled(True)

    def add_message(self, sender, message, is_user):
        """Добавление сообщения в чат"""
        message_widget = ChatMessageWidget(f"<b>{sender}:</b><br>{message}", is_user)
        self.chat_layout.addWidget(message_widget)

        # Прокрутка к последнему сообщению
        self.chat_scroll.verticalScrollBar().setValue(
            self.chat_scroll.verticalScrollBar().maximum()
        )

    def clear_chat(self):
        """Очистка чата"""
        for i in reversed(range(self.chat_layout.count())):
            self.chat_layout.itemAt(i).widget().setParent(None)
        self.add_message("Система", "Чат очищен", False)

    def set_buttons_enabled(self, enabled):
        """Включение/выключение кнопок"""
        self.send_button.setEnabled(enabled)
        self.clear_button.setEnabled(enabled)
        self.token_button.setEnabled(enabled)
        self.input_field.setEnabled(enabled)


def main():
    app = QApplication(sys.argv)

    # Установка стиля приложения
    app.setStyle('Fusion')

    window = GigaChatApp()
    window.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()