import mysql.connector
import pyodbc

def get_mssql_table_schema(
    host,
    user,
    password,
    database_name,
    table_name
):

    conn = pyodbc.connect(
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={host};"
        f"DATABASE={database_name};"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )

    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT
            COLUMN_NAME,
            DATA_TYPE
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_NAME = ?
        ORDER BY ORDINAL_POSITION
        """,
        table_name
    )

    columns = cursor.fetchall()

    conn.close()

    schema = []

    for col in columns:

        datatype = col[1].lower()

        if datatype.startswith("varchar"):
            datatype = "varchar"

        elif datatype.startswith("char"):
            datatype = "char"

        elif datatype.startswith("int"):
            datatype = "int"

        schema.append(
            (
                col[0].lower(),
                datatype
            )
        )

    return schema
    
def get_mssql_object_type(
    host,
    user,
    password,
    database_name,
    object_name
):

    conn = pyodbc.connect(
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={host};"
        f"DATABASE={database_name};"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )

    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT TABLE_TYPE
        FROM INFORMATION_SCHEMA.TABLES
        WHERE TABLE_NAME = ?
        """,
        object_name
    )

    result = cursor.fetchone()

    conn.close()

    if result:

        if result[0] == "BASE TABLE":
            return "TABLE"

        return "VIEW"

    return "UNKNOWN"
def get_mssql_objects(
    host,
    user,
    password,
    database_name
):

    conn = pyodbc.connect(
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={host};"
        f"DATABASE={database_name};"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )

    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT TABLE_NAME,
               TABLE_TYPE
        FROM INFORMATION_SCHEMA.TABLES
        """
    )

    objects = cursor.fetchall()

    conn.close()

    result = []

    for obj in objects:

        if obj[1] == "BASE TABLE":

            result.append(
                (
                    obj[0],
                    "TABLE"
                )
            )

        else:

            result.append(
                (
                    obj[0],
                    "VIEW"
                )
            )

    return result
def get_mssql_object_details(
    host,
    user,
    password,
    database_name,
    object_name,
    object_type
):

    conn = pyodbc.connect(
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={host};"
        f"DATABASE={database_name};"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )

    cursor = conn.cursor()

    cursor.execute(
        f"""
        SELECT COLUMN_NAME
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_NAME='{object_name}'
        """
    )

    columns = cursor.fetchall()

    column_count = len(columns)

    record_count = 0

    try:

        cursor.execute(
            f"SELECT COUNT(*) FROM [{object_name}]"
        )

        record_count = cursor.fetchone()[0]

    except:

        record_count = 0

    conn.close()

    return {
        "name": object_name,
        "type": object_type,
        "columns": column_count,
        "records": record_count
    }

def get_mssql_databases(
    host,
    user,
    password
):

    conn = pyodbc.connect(
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={host};"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )

    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT name
        FROM sys.databases
        WHERE database_id > 4
        """
    )

    databases = cursor.fetchall()

    conn.close()

    return [
        db[0]
        for db in databases
    ]

def test_mysql_connection(
    host,
    user,
    password
):

    try:

        conn = mysql.connector.connect(
            host=host,
            user=user,
            password=password
        )

        conn.close()

        return True

    except:

        return False

def test_mssql_connection(
    host,
    user,
    password
):

    try:

        conn = pyodbc.connect(
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={host};"
            "Trusted_Connection=yes;"
            "TrustServerCertificate=yes;"
        )

        conn.close()

        return True

    except Exception as e:

        print("MSSQL ERROR:", e)

        return False    

def get_mysql_databases(
    host,
    user,
    password
):

    conn = mysql.connector.connect(
        host=host,
        user=user,
        password=password
    )

    cursor = conn.cursor()

    cursor.execute(
        "SHOW DATABASES"
    )

    databases = cursor.fetchall()

    conn.close()

    system_dbs = [
        "information_schema",
        "mysql",
        "performance_schema",
        "sys"
    ]

    return [
        db[0]
        for db in databases
        if db[0] not in system_dbs
    ]


def get_mysql_objects(
    host,
    user,
    password,
    database_name
):

    conn = mysql.connector.connect(
        host=host,
        user=user,
        password=password,
        database=database_name
    )

    cursor = conn.cursor()

    cursor.execute(
        "SHOW FULL TABLES"
    )

    objects = cursor.fetchall()

    conn.close()

    return objects


def get_object_names(
    host,
    user,
    password,
    database_name
):

    conn = mysql.connector.connect(
        host=host,
        user=user,
        password=password,
        database=database_name
    )

    cursor = conn.cursor()

    cursor.execute(
        "SHOW FULL TABLES"
    )

    objects = cursor.fetchall()

    conn.close()

    return [
        obj[0]
        for obj in objects
    ]


def preview_object(
    host,
    user,
    password,
    database_name,
    table_name
):

    conn = mysql.connector.connect(
        host=host,
        user=user,
        password=password,
        database=database_name
    )

    cursor = conn.cursor()

    cursor.execute(
        f"SELECT * FROM `{table_name}` LIMIT 100"
    )

    rows = cursor.fetchall()

    columns = [
        column[0]
        for column in cursor.description
    ]

    conn.close()

    return columns, rows

def get_table_schema(
    host,
    user,
    password,
    database_name,
    table_name
):

    conn = mysql.connector.connect(
        host=host,
        user=user,
        password=password,
        database=database_name
    )

    cursor = conn.cursor()

    cursor.execute(
        f"SHOW COLUMNS FROM `{table_name}`"
    )

    columns = cursor.fetchall()

    conn.close()

    schema = []

    for col in columns:

        datatype = col[1].lower()

        if datatype.startswith("varchar"):
            datatype = "varchar"

        elif datatype.startswith("char"):
            datatype = "char"

        elif datatype.startswith("int"):
            datatype = "int"

        schema.append(
            (
                col[0].lower(),
                datatype
            )
        )

    return schema

def get_object_type(
    host,
    user,
    password,
    database_name,
    object_name
):

    conn = mysql.connector.connect(
        host=host,
        user=user,
        password=password,
        database=database_name
    )

    cursor = conn.cursor()

    cursor.execute(
        "SHOW FULL TABLES"
    )

    objects = cursor.fetchall()

    conn.close()

    for obj in objects:

        if obj[0] == object_name:

            if obj[1] == "BASE TABLE":
                return "TABLE"

            return obj[1]

    return "UNKNOWN"

def preview_mssql_object(
    host,
    user,
    password,
    database_name,
    table_name
):

    conn = pyodbc.connect(
        f"DRIVER={{ODBC Driver 17 for SQL Server}};"
        f"SERVER={host};"
        f"DATABASE={database_name};"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )

    cursor = conn.cursor()

    cursor.execute(
        f"SELECT TOP 100 * FROM [{table_name}]"
    )

    rows = cursor.fetchall()

    columns = [
        column[0]
        for column in cursor.description
    ]

    conn.close()

    return columns, rows

def get_object_details(
    host,
    user,
    password,
    database_name,
    object_name,
    object_type
):

    conn = mysql.connector.connect(
        host=host,
        user=user,
        password=password,
        database=database_name
    )

    cursor = conn.cursor()

    cursor.execute(
        f"SHOW COLUMNS FROM `{object_name}`"
    )

    columns = cursor.fetchall()

    column_count = len(columns)

    record_count = 0

    try:

        cursor.execute(
            f"SELECT COUNT(*) FROM `{object_name}`"
        )

        record_count = cursor.fetchone()[0]

    except:

        record_count = 0

    conn.close()

    return {
        "name": object_name,
        "type": object_type,
        "columns": column_count,
        "records": record_count
    }