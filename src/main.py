import sys
# pyrefly: ignore [missing-import]
from PyQt6.QtWidgets import QApplication
# pyrefly: ignore [missing-import]
from views.main import MainWindow

def main():
    # Inicializa o motor do ciclo de vida do PyQt
    app = QApplication(sys.argv)
    
    # Instancia e exibe a janela principal
    window = MainWindow()
    window.show()
    
    # Finaliza o processo do Python de forma limpa quando a janela fecha
    sys.exit(app.exec())

if __name__ == "__main__":
    main()