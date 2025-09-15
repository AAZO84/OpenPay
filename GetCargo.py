import requests
from requests.auth import HTTPBasicAuth
import pyodbc
import datetime

def log_message(message):
    with open("GetCargo.log", "a", encoding="utf-8") as log_file:
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_file.write(f"[{timestamp}] {message}\n")

# Parámetros de conexión a SQL Server
server_sql = 'tcp:10.122.114.21'
database_sql = 'FERBEL-TEST'
username_sql = 'sa'
password_sql = 'P4ssw0rd'


# Conectar con SQL Server

connection_string = (
        f'DRIVER=ODBC Driver 18 for SQL Server;'
        f'SERVER={server_sql};DATABASE={database_sql};'
        f'UID={username_sql};PWD={password_sql};'
        'TrustServerCertificate=yes;'
    )

try:
    conexion = pyodbc.connect(connection_string)
    cursor = conexion.cursor()
    log_message("Conexión a SQL Server exitosa.")
except Exception as e:
    log_message(f"Error de conexión a SQL Server: {e}")
    raise

try:
    cursor.execute( "SELECT U_PS_OrderID FROM [@PS_STATUS_LINK_PAGO] WHERE U_PS_ID IS NULL AND U_PS_FechaCrea >= DATEADD(DAY, -5, CAST(GETDATE() AS DATE))"
)
    Idconsulta = cursor.fetchall()
    log_message(f"Consulta SQL ejecutada. Registros encontrados: {len(Idconsulta)}")
except Exception as e:
    log_message(f"Error al ejecutar consulta SQL: {e}")
    cursor.close()
    conexion.close()
    raise

# Parametros de  API

Usuario = 'sk_8091ebfa4326453abda77ee85d16c84e:'
Contraseña = ''
#url = f'https://sandbox-api.openpay.mx/v1/mbi0lotlgj9ew0apeylw/charges?order_id={Idconsulta}&status=completed'
auth = HTTPBasicAuth(Usuario, Contraseña)


for row in Idconsulta:
    order_id = row[0]
    url = f'https://sandbox-api.openpay.mx/v1/mbi0lotlgj9ew0apeylw/charges?order_id={order_id}&status=completed'
    try:
        response = requests.get(url, auth=auth)
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list) and len(data) > 0:
                for cargo in data:
                    Id = cargo.get('id')
                    Status = cargo.get('status')
                    method = cargo.get('method')
                    operation_date = cargo.get('operation_date')

                    # Actualizar la tabla con los datos de la API
                    cursor.execute("""
                        UPDATE [@PS_STATUS_LINK_PAGO]
                        SET U_PS_ID = ?, U_PS_Status = ?, U_PS_Method = ?, U_PS_OperDate = ?
                        WHERE U_PS_OrderID = ?
                    """, (Id, Status, method, operation_date, order_id))
                    conexion.commit()

                    log_message(f'Actualizado OrderID {order_id}: ID={Id}, Status={Status}, Method={method}, Operation Date={operation_date}')
            else:
                log_message(f'No se encontraron cargos para order_id {order_id} o la respuesta no es una lista.')
        else:
            log_message(f'Error en la petición para order_id {order_id}: {response.status_code}')
    except Exception as e:
        log_message(f'Error procesando order_id {order_id}: {e}')

cursor.close()
conexion.close()
log_message("Ejecución finalizada.")



#url = f'http://api.weatherapi.com/v1/current.json?key={API_KEY}&q={ciudad}&aqi=no'
