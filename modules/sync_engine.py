import pyodbc
import mysql.connector
from datetime import datetime

def replicate_selected_objects(
    source_type,
    destination_type,

    source_host,
    source_user,
    source_password,
    source_db,

    destination_host,
    destination_user,
    destination_password,
    destination_db,

    selected_objects,
    mappings
):

    if source_type == "MYSQL":

        source_conn = mysql.connector.connect(
            host=source_host,
            user=source_user,
            password=source_password,
            database=source_db
        )

    else:

        source_conn = pyodbc.connect(
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={source_host};"
            f"DATABASE={source_db};"
            "Trusted_Connection=yes;"
            "TrustServerCertificate=yes;"
        )


    if destination_type == "MYSQL":

        destination_conn = mysql.connector.connect(
            host=destination_host,
            user=destination_user,
            password=destination_password,
            database=destination_db
        )

    else:

        destination_conn = pyodbc.connect(
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={destination_host};"
            f"DATABASE={destination_db};"
            "Trusted_Connection=yes;"
            "TrustServerCertificate=yes;"
        )
    print("SOURCE TYPE =", source_type)
    print("DESTINATION TYPE =", destination_type)
    source_cursor = source_conn.cursor()
    destination_cursor = destination_conn.cursor()

    results = []

    total_inserted = 0
    total_updated = 0

    for source_table in selected_objects:

        target_table = mappings.get(
            source_table
        )

        if target_table == "SKIP":

            results.append(
                f"{source_table}: skipped"
            )

            continue

        if target_table == "CREATE_NEW":

            target_table = source_table

        #source_cursor.execute(
        #    f"SHOW CREATE TABLE `{source_table}`"
        #)

        #create_sql = source_cursor.fetchone()[1]

        #create_sql = create_sql.replace(
        #    f"CREATE TABLE `{source_table}`",
        #    f"CREATE TABLE IF NOT EXISTS `{target_table}`"
        #)

        #destination_cursor.execute(
        #    create_sql
        #)

        if source_type == "MYSQL":

            source_cursor.execute(
                f"SELECT * FROM `{source_table}`"
            )

        else:

            source_cursor.execute(
                f"SELECT * FROM [{source_table}]"
            )

        rows = source_cursor.fetchall()

        if not rows:

            results.append(
                f"{source_table}: no data"
            )

            continue

        columns = [
            column[0]
            for column in source_cursor.description
        ]

        if destination_type == "MYSQL":

            placeholders = ", ".join(
                ["%s"] * len(columns)
            )

            if len(columns) > 1:

                update_clause = ", ".join(
                    [
                        f"`{col}`=VALUES(`{col}`)"
                        for col in columns[1:]
                    ]
                )

                insert_sql = f"""
                INSERT INTO `{target_table}`
                ({','.join([f'`{c}`' for c in columns])})
                VALUES ({placeholders})
                ON DUPLICATE KEY UPDATE
                {update_clause}
                """

            else:

                insert_sql = f"""
                INSERT IGNORE INTO `{target_table}`
                ({','.join([f'`{c}`' for c in columns])})
                VALUES ({placeholders})
                """

        else:

            placeholders = ", ".join(
                ["?"] * len(columns)
            )

            insert_sql = f"""
            INSERT INTO {target_table}
            ({','.join(columns)})
            VALUES ({placeholders})
            """
        inserted = 0
        updated = 0

        for row in rows:

            row = tuple(row)

            try:

                destination_cursor.execute(
                    insert_sql,
                    row
                )

            except Exception as e:

                if (
                    destination_type == "MSSQL"
                    and
                    "Invalid object name" in str(e)
                ):

                    cols = []

                    for col in columns:

                        cols.append(
                            f"[{col}] VARCHAR(255)"
                        )

                    create_sql = f"""
                    CREATE TABLE [{target_table}]
                    (
                        {','.join(cols)}
                    )
                    """

                    print(create_sql)

                    destination_cursor.execute(
                        create_sql
                    )

                    destination_conn.commit()

                    destination_cursor.execute(
                        insert_sql,
                        row
                    )

                else:

                    raise

            if destination_cursor.rowcount == 1:

                inserted += 1

            elif destination_cursor.rowcount == 2:

                updated += 1

        destination_conn.commit()

        total_inserted += inserted
        total_updated += updated

        results.append(
            f"{source_table} -> {target_table}: Inserted={inserted}, Updated={updated}"
        )

    source_conn.close()
    destination_conn.close()

    return {

        "results": results,

        "objects_synced":
        len(selected_objects),

        "rows_inserted":
        total_inserted,

        "rows_updated":
        total_updated
    }


    
def replicate_database(
    host,
    user,
    password,
    source_db,
    destination_db
):
    if source_type == "MYSQL":

        source_conn = mysql.connector.connect(
            host=source_host,
            user=source_user,
            password=source_password,
            database=source_db
        )

    else:

        source_conn = pyodbc.connect(
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={source_host};"
            f"DATABASE={source_db};"
            "Trusted_Connection=yes;"
            "TrustServerCertificate=yes;"
        )


    if destination_type == "MYSQL":

        destination_conn = mysql.connector.connect(
            host=destination_host,
            user=destination_user,
            password=destination_password,
            database=destination_db
        )

    else:

        destination_conn = pyodbc.connect(
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={destination_host};"
            f"DATABASE={destination_db};"
            "Trusted_Connection=yes;"
            "TrustServerCertificate=yes;"
        )
    source_cursor = source_conn.cursor()
    destination_cursor = destination_conn.cursor()

    source_cursor.execute("SHOW TABLES")

    tables = source_cursor.fetchall()

    if not tables:

        destination_cursor.execute("SHOW TABLES")

        destination_tables = destination_cursor.fetchall()

        dropped = 0

        for table in destination_tables:

            table_name = table[0]

            destination_cursor.execute(
                f"DROP TABLE `{table_name}`"
            )

            dropped += 1

        destination_conn.commit()

        source_conn.close()
        destination_conn.close()

        return {
            "results": [
                f"Source database empty. Removed {dropped} tables from destination."
            ],
            "objects_synced": 0,
            "rows_inserted": 0,
            "rows_updated": 0
        }

    results = []

    total_inserted = 0
    total_updated = 0

    for table in tables:

        table_name = table[0]

        source_cursor.execute(
            f"SHOW CREATE TABLE `{table_name}`"
        )

        create_sql = source_cursor.fetchone()[1]

        create_sql = create_sql.replace(
            f"CREATE TABLE `{table_name}`",
            f"CREATE TABLE IF NOT EXISTS `{table_name}`"
        )

        destination_cursor.execute(create_sql)

        source_cursor.execute(
            f"SELECT * FROM `{table_name}`"
        )

        rows = source_cursor.fetchall()

        if not rows:

            results.append(
                f"{table_name}: no data"
            )

            continue

        columns = [
            column[0]
            for column in source_cursor.description
        ]

        if destination_type == "MYSQL":

            placeholders = ", ".join(
                ["%s"] * len(columns)
            )

        else:

            placeholders = ", ".join(
                ["?"] * len(columns)
            )

        update_clause = ", ".join(
            [
                f"{col}=VALUES({col})"
                for col in columns[1:]
            ]
        )

        insert_sql = f"""
        INSERT INTO `{table_name}`
        ({','.join(columns)})
        VALUES ({placeholders})
        ON DUPLICATE KEY UPDATE
        {update_clause}
        """

        inserted = 0
        updated = 0

        for row in rows:

            destination_cursor.execute(
                insert_sql,
                row
            )

            if destination_cursor.rowcount == 1:
                inserted += 1

            elif destination_cursor.rowcount == 2:
                updated += 1

        destination_conn.commit()

        total_inserted += inserted
        total_updated += updated

        results.append(
            f"{table_name}: Inserted={inserted}, Updated={updated}"
        )

    source_conn.close()
    destination_conn.close()

    return {
        "results": results,
        "objects_synced": len(tables),
        "rows_inserted": total_inserted,
        "rows_updated": total_updated
    }