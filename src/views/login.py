# pyrefly: ignore [missing-import]
from PyQt6.QtWidgets import QWidget, QLabel, QLineEdit, QPushButton, QVBoxLayout, QMessageBox
# pyrefly: ignore [missing-import]
from PyQt6.QtCore import Qt, pyqtSignal
# pyrefly: ignore [missing-import]
from lib.supabase.client import supabase

class LoginView(QWidget):
    # Sinal personalizado que avisa a janela principal que o login deu certo
    login_success = pyqtSignal(list) # Envia a lista de credenciais baixadas do cofre

    def __init__(self):
        super().__init__()

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(15)

        # Título
        self.title_label = QLabel("🔒 Acesso Restrito - Movvi Cobrança")
        self.title_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #2c3e50; margin-bottom: 20px;")
        layout.addWidget(self.title_label, alignment=Qt.AlignmentFlag.AlignCenter)

        # Campo de E-mail
        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("E-mail corporativo")
        self.email_input.setFixedWidth(300)
        self.email_input.setStyleSheet("padding: 8px; font-size: 14px; border: 1px solid #bdc3c7; border-radius: 4px;")
        layout.addWidget(self.email_input, alignment=Qt.AlignmentFlag.AlignCenter)

        # Campo de Senha
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Senha")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setFixedWidth(300)
        self.password_input.setStyleSheet("padding: 8px; font-size: 14px; border: 1px solid #bdc3c7; border-radius: 4px;")
        layout.addWidget(self.password_input, alignment=Qt.AlignmentFlag.AlignCenter)

        # Botão de Entrar
        self.login_button = QPushButton("Autenticar e Carregar Chaves")
        self.login_button.setFixedWidth(300)
        self.login_button.setStyleSheet("padding: 10px; font-size: 14px; font-weight: bold; background-color: #2980b9; color: white; border: none; border-radius: 4px;")
        self.login_button.clicked.connect(self.handle_login)
        layout.addWidget(self.login_button, alignment=Qt.AlignmentFlag.AlignCenter)

    def handle_login(self):
        email = self.email_input.text().strip()
        password = self.password_input.text().strip()

        if not email or not password:
            QMessageBox.warning(self, "Aviso", "Por favor, preencha todos os campos.")
            return

        self.login_button.setEnabled(False)
        self.login_button.setText("Conectando ao Supabase...")

        try:
            # 1. Tenta autenticar o usuário no Supabase Auth
            auth_response = supabase.auth.sign_in_with_password({"email": email, "password": password})
            
            if auth_response.user:
                # 2. Se logou, o RLS nos dá acesso para baixar os dados do cofre mldb_config
                vault_response = supabase.table("mldb_config").select("*").execute()
                
                # 3. Dispara o sinal enviando as configurações direto para a memória RAM
                self.login_success.emit(vault_response.data)
            else:
                raise Exception("Usuário inválido")

        except Exception as e:
            QMessageBox.critical(self, "Erro de Autenticação", f"Falha ao entrar: {str(e)}")
            self.login_button.setEnabled(True)
            self.login_button.setText("Autenticar e Carregar Chaves")