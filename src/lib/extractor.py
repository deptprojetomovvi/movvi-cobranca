import pandas as pd
# pyrefly: ignore [missing-import]
import pyodbc
import pymysql
from lib.db.connectors import _get_best_mssql_driver
from urllib.parse import urlparse

# AJUSTE AQUI: O nome da coluna retornada pela Senior que casa com o fs_conhecimento_id do MySQL
CHAVE_LIGACAO_SENIOR = "NR_CONHECIMENTO_MOVVI" 

def encontrar_coluna_titulo(df):
    """Procura as variações de títulos de forma totalmente case-insensitive"""
    possiveis_nomes = ["NR_TITULO", "Nº TITULO", "TITULO", "N TITULO"]
    
    # Cria um dicionário normalizado: { "NR_TITULO": "Nr_Titulo_Original" }
    colunas_normalizadas = {str(col).upper().strip(): col for col in df.columns}
    
    for nome in possiveis_nomes:
        if nome in colunas_normalizadas:
            return colunas_normalizadas[nome]
            
    return None

def executar_pipeline_extracao(credentials, file_path):
    """Executa o cruzamento completo entre o arquivo, Senior e MySQL"""
    try:
        # 1. Leitura Inteligente do Arquivo
        if file_path.endswith('.csv'):
            df = pd.read_csv(file_path)
        else:
            df = pd.read_excel(file_path)

        column_encontrada = encontrar_coluna_titulo(df)
        if not column_encontrada:
            return False, "Erro: Nenhuma coluna correspondente a 'NR_TITULO', 'Nº TITULO', 'TITULO' ou 'N TITULO' foi encontrada no arquivo."

        # Extrai os títulos limpando linhas vazias e duplicadas
        titulos = df[column_encontrada].dropna().astype(str).str.strip().unique().tolist()
        if not titulos:
            return False, "Erro: A coluna de títulos foi encontrada, mas está vazia."

        # 2. Consulta na Base Senior (MSSQL)
        config_ms = next((item for item in credentials if str(item.get("type")).lower() == "mssql"), None)
        driver_ms = _get_best_mssql_driver()
        
        if not config_ms or not driver_ms:
            return False, "Erro: Configurações do MSSQL indisponíveis na memória."

        conn_str_ms = (
            f"DRIVER={{{driver_ms}}};SERVER={config_ms['server']},{config_ms['port']};"
            f"DATABASE={config_ms['database']};UID={config_ms['user']};PWD={config_ms['password']};"
            f"Encrypt=yes;TrustServerCertificate=yes;Connection Timeout=15;"
        )

        # Monta a query parametrizada com segurança para evitar SQL Injection
        format_placeholders = ",".join(["?"] * len(titulos))
        query_ms = f"SELECT * FROM SAPIENS_QA.USU_VCTECEU WHERE NR_TITULO IN ({format_placeholders})"

        with pyodbc.connect(conn_str_ms) as conn_ms:
            with conn_ms.cursor() as cursor_ms:
                cursor_ms.execute(query_ms, titulos)
                # Transforma as linhas retornadas em dicionários Python para fácil manipulação
                colunas_ms = [col[0] for col in cursor_ms.description]
                resultados_senior = [dict(zip(colunas_ms, row)) for row in cursor_ms.fetchall()]

        if not resultados_senior:
            return False, "A consulta no MSSQL da Senior não retornou nenhum registro para os títulos informados."

        # 3. Coleta das chaves de ligação para o MySQL
        # Busca o valor da chave que vai alimentar o próximo banco
        chaves_mysql = list({str(row[CHAVE_LIGACAO_SENIOR]).strip() for row in resultados_senior if row.get(CHAVE_LIGACAO_SENIOR)})
        
        if not chaves_mysql:
            return False, f"Erro: Não foi possível extrair a coluna '{CHAVE_LIGACAO_SENIOR}' do resultado da Senior para buscar no MySQL."

        # 4. Consulta no MySQL
        config_my = next((item for item in credentials if str(item.get("type")).lower() == "mysql"), None)
        if not config_my:
            return False, "Erro: Configurações do MySQL indisponíveis na memória."

        # Decodificação segura dos parâmetros
        if config_my.get("server") and config_my.get("user"):
            host, user, password = config_my["server"], config_my["user"], config_my["password"]
            port = int(config_my["port"]) if config_my.get("port") else 3306
            database = config_my.get("database") or ""
        else:
            parsed_url = urlparse(config_my.get("url", ""))
            host, user, password, port = parsed_url.hostname, parsed_url.username, parsed_url.password, parsed_url.port or 3306
            database = parsed_url.path[1:]

        # Monta a query do MySQL baseado nas chaves obtidas
        placeholders_my = ",".join(["%s"] * len(chaves_mysql))
        query_my = f"SELECT * FROM t_cte_xml WHERE fs_conhecimento_id IN ({placeholders_my})"

        with pymysql.connect(host=host, user=user, password=password, port=port, database=database) as conn_my:
            with conn_my.cursor(pymysql.cursors.DictCursor) as cursor_my:
                cursor_my.execute(query_my, chaves_mysql)
                resultados_mysql = cursor_my.fetchall()

        # 5. Consolidação Final dos Resultados
        return True, {
            "total_titulos_arquivos": len(titulos),
            "registros_senior": resultados_senior,
            "registros_mysql": resultados_mysql
        }

    except Exception as e:
        return False, f"Ocorreu uma falha crítica durante o processamento:\n{str(e)}"