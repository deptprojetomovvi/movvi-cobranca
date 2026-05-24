from urllib.parse import urlparse
# pyrefly: ignore [missing-import]
import pyodbc
import pymysql

def _get_best_mssql_driver():
    """Vasculha o Windows e retorna o melhor driver SQL Server disponível"""
    installed_drivers = pyodbc.drivers()
    
    # Lista de prioridades do mais moderno ao mais antigo
    priorities = [
        "ODBC Driver 18 for SQL Server",
        "ODBC Driver 17 for SQL Server",
        "ODBC Driver 13.1 for SQL Server",
        "ODBC Driver 11 for SQL Server",
        "SQL Server Native Client 11.0",
        "SQL Server" # Último caso (o fóssil dos anos 90)
    ]
    
    for driver in priorities:
        if driver in installed_drivers:
            return driver
            
    return None

def test_mssql_connection(credentials):
    """Tenta conectar ao SQL Server da Senior auto-detectando o driver"""
    try:
        config = next((item for item in credentials if str(item.get("type")).lower() == "mssql"), None)
        if not config:
            return False, "Credenciais do MSSQL não encontradas no cofre remoto."

        # Detecta o driver instalado na máquina atual
        chosen_driver = _get_best_mssql_driver()
        if not chosen_driver:
            return False, "Nenhum driver ODBC de SQL Server foi encontrado instalado neste Windows."

        print(f"📦 [MSSQL] Usando o driver detectado: {chosen_driver}")

        # Monta a string com o driver dinâmico
        conn_str = (
            f"DRIVER={{{chosen_driver}}};"
            f"SERVER={config['server']},{config['port']};"
            f"DATABASE={config['database']};"
            f"UID={config['user']};"
            f"PWD={config['password']};"
            f"Encrypt=yes;"
            f"TrustServerCertificate=yes;"
            f"Connection Timeout=8;"
        )
        
        conn = pyodbc.connect(conn_str)
        conn.close()
        return True, f"Conexão estabelecida com sucesso usando o driver: {chosen_driver}!"
    except Exception as e:
        return False, f"Falha ao conectar no MSSQL (Senior):\n{str(e)}"

def test_mysql_connection(credentials):
    """Tenta conectar ao MySQL usando dados estruturados da RAM (imune a caracteres como #)"""
    try:
        config = next((item for item in credentials if str(item.get("type")).lower() == "mysql"), None)
        if not config:
            return False, "Credenciais do MySQL não encontradas no cofre remoto."

        # Se houver dados nas colunas separadas, usamos elas diretamente
        if config.get("server") and config.get("user"):
            host = config.get("server")
            user = config.get("user")
            password = config.get("password")
            
            # Converte a porta com segurança se ela vier do Supabase
            port_val = config.get("port")
            port = int(port_val) if port_val else 3306
            database = config.get("database") or ""
            
        else:
            # Fallback para o formato antigo de URL caso as colunas separadas estejam vazias
            url_completa = config.get("url")
            if not url_completa:
                return False, "Credenciais estruturadas (server/user) ou URL do MySQL não configuradas."
            
            parsed_url = urlparse(url_completa)
            host = parsed_url.hostname
            user = parsed_url.username
            password = parsed_url.password
            port = parsed_url.port or 3306
            database = parsed_url.path[1:]

        # Conecta usando os parâmetros limpos
        conn = pymysql.connect(
            host=host,
            user=user,
            password=password,
            port=port,
            database=database,
            connect_timeout=8
        )
        conn.close()
        return True, "Conexão com o banco MySQL estabelecida com sucesso!"
    except Exception as e:
        return False, f"Falha ao conectar no MySQL:\n{str(e)}"