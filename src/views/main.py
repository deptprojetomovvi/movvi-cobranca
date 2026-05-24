import os
import pandas as pd
# pyrefly: ignore [missing-import]
from PyQt6.QtWidgets import QMainWindow, QStackedWidget, QLabel, QVBoxLayout, QWidget, QPushButton, QMessageBox, QBoxLayout, QHBoxLayout, QFileDialog
# pyrefly: ignore [missing-import]  
from PyQt6.QtCore import Qt
# pyrefly: ignore [missing-import]
from views.login import LoginView

# pyrefly: ignore [missing-import]
from lib.db.connectors import test_mssql_connection, test_mysql_connection
from lib.extractor import executar_pipeline_extracao

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Movvi Cobrança - Extrator Desktop")
        self.setMinimumSize(800, 600)

        self.db_credentials = []
        self.caminho_arquivo_selecionado = ""

        self.stacked_widget = QStackedWidget()
        self.setCentralWidget(self.stacked_widget)

        self.login_view = LoginView()
        self.dashboard_view = QWidget()

        self.stacked_widget.addWidget(self.login_view)
        self.stacked_widget.addWidget(self.dashboard_view)

        self.login_view.login_success.connect(self.on_login_success)
        self.setup_dashboard_ui()

    def setup_dashboard_ui(self):
        layout = QVBoxLayout(self.dashboard_view)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(15)

        # Cabeçalho
        self.welcome_label = QLabel("🔑 Painel de Operações - Conectado")
        self.welcome_label.setStyleSheet("font-size: 22px; font-weight: bold; color: #27ae60;")
        layout.addWidget(self.welcome_label, alignment=Qt.AlignmentFlag.AlignCenter)

        # Botões de Teste de Conexão Rápida
        btn_layout = QHBoxLayout()
        self.btn_test_senior = QPushButton("🔌 Testar Senior (MSSQL)")
        self.btn_test_senior.setStyleSheet("padding: 8px; font-weight: bold; background-color: #34495e; color: white; border-radius: 4px;")
        self.btn_test_senior.clicked.connect(self.run_test_senior)
        btn_layout.addWidget(self.btn_test_senior)

        self.btn_test_mysql = QPushButton("🐬 Testar MySQL")
        self.btn_test_mysql.setStyleSheet("padding: 8px; font-weight: bold; background-color: #e67e22; color: white; border-radius: 4px;")
        self.btn_test_mysql.clicked.connect(self.run_test_mysql)
        btn_layout.addWidget(self.btn_test_mysql)
        layout.addLayout(btn_layout)

        layout.addWidget(QLabel("<hr style='width:100%; border:0; height:1px; background:#bdc3c7;'>"))

        # SEÇÃO DE EXTRAÇÃO REAL
        self.section_title = QLabel("📊 Fluxo de Extração de Dados")
        self.section_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #2c3e50; margin-top: 10px;")
        layout.addWidget(self.section_title, alignment=Qt.AlignmentFlag.AlignCenter)

        # Botão para Selecionar Arquivo
        self.btn_select_file = QPushButton("📂 Selecionar Planilha ou CSV (.xlsx, .csv)")
        self.btn_select_file.setStyleSheet("padding: 12px; font-weight: bold; background-color: #2980b9; color: white; border-radius: 5px; min-width: 400px;")
        self.btn_select_file.clicked.connect(self.abrir_seletor_arquivo)
        layout.addWidget(self.btn_select_file, alignment=Qt.AlignmentFlag.AlignCenter)

        # Label indicador do arquivo selecionado
        self.lbl_file_status = QLabel("Nenhum arquivo selecionado no momento.")
        self.lbl_file_status.setStyleSheet("font-size: 13px; color: #7f8c8d; font-style: italic;")
        layout.addWidget(self.lbl_file_status, alignment=Qt.AlignmentFlag.AlignCenter)

        # Botão de Ação Principal (Executar Cruzamento)
        self.btn_execute = QPushButton("⚡ Executar Extração e Consolidação")
        self.btn_execute.setEnabled(False) # Só ativa após escolher o arquivo
        self.btn_execute.setStyleSheet("padding: 15px; font-size: 15px; font-weight: bold; background-color: #27ae60; color: white; border-radius: 5px; min-width: 400px; margin-top: 15px;")
        self.btn_execute.clicked.connect(self.disparar_extracao)
        layout.addWidget(self.btn_execute, alignment=Qt.AlignmentFlag.AlignCenter)

    def on_login_success(self, credentials_list):
        self.db_credentials = credentials_list
        QMessageBox.information(self, "Cofre Liberado", "Autenticação aceita. Chaves de intranet carregadas na memória RAM.")
        self.stacked_widget.setCurrentIndex(1)

    def abrir_seletor_arquivo(self):
        caminho, _ = QFileDialog.getOpenFileName(
            self, "Selecionar Arquivo de Títulos", "", "Arquivos Suportados (*.csv *.xlsx)"
        )
        if caminho:
            self.caminho_arquivo_selecionado = caminho
            nome_arquivo = os.path.basename(caminho)
            self.lbl_file_status.setText(f"Arquivo Carregado: {nome_arquivo}")
            self.btn_execute.setEnabled(True)
            self.btn_select_file.setText("🔄 Alterar Arquivo Selecionado")

    def disparar_extracao(self):
        self.btn_execute.setEnabled(False)
        self.btn_execute.setText("Processando Cruzamento de Dados...")
        
        sucesso, resultado = executar_pipeline_extracao(self.db_credentials, self.caminho_arquivo_selecionado)
        
        if sucesso:
            # Geração automatizada do relatório consolidado
            try:
                pasta_destino = QFileDialog.getExistingDirectory(self, "Selecionar pasta para salvar o resultado")
                if pasta_destino:
                    df_senior = pd.DataFrame(resultado["registros_senior"])
                    df_mysql = pd.DataFrame(resultado["registros_mysql"])
                    
                    caminho_saida = os.path.join(pasta_destino, "resultado_consolidado_movvi.xlsx")
                    with pd.ExcelWriter(caminho_saida) as writer:
                        df_senior.to_excel(writer, sheet_name="Dados_Senior", index=False)
                        df_mysql.to_excel(writer, sheet_name="Dados_XML_MySQL", index=False)
                        
                    QMessageBox.information(self, "Sucesso Total!", f"Processamento concluído!\n\n• {resultado['total_titulos_arquivos']} títulos lidos\n• {len(df_senior)} registros encontrados na Senior\n• {len(df_mysql)} XMLs encontrados no MySQL\n\nSalvo em: {caminho_saida}")
            except Exception as e:
                QMessageBox.warning(self, "Exportação", f"Erro ao salvar arquivo excel: {str(e)}")
        else:
            QMessageBox.critical(self, "Falha na Extração", resultado)
            
        self.btn_execute.setEnabled(True)
        self.btn_execute.setText("⚡ Executar Extração e Consolidação")

    def run_test_senior(self):
        success, message = test_mssql_connection(self.db_credentials)
        QMessageBox.information(self, "MSSQL", message) if success else QMessageBox.critical(self, "MSSQL", message)

    def run_test_mysql(self):
        success, message = test_mysql_connection(self.db_credentials)
        QMessageBox.information(self, "MySQL", message) if success else QMessageBox.critical(self, "MySQL", message)