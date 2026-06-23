from modules.connection_manager import (
    get_mysql_objects,
    get_mssql_objects,
    get_object_details,
    get_object_names,
    preview_object,
    get_object_type,
    get_mssql_object_details,
    get_mssql_object_type,
    get_mssql_table_schema,
    preview_mssql_object
)   

from modules.connection_manager import (
    test_mysql_connection,
    get_mysql_databases,
    test_mssql_connection,
    get_mssql_databases,
    get_table_schema
)

from modules.sync_engine import (
    replicate_selected_objects
)
from modules.preview_engine import preview_table
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    session
)
from database.mysqlconnection import get_connection
from modules.object_browser import get_tables, get_databases
app = Flask(__name__)
app.secret_key = "replicationtool"

@app.route("/preview_source/<table_name>")
def preview_source(table_name):

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM source_connections LIMIT 1"
    )

    source = cursor.fetchone()

    conn.close()

    if source[1] == "MYSQL":

        columns, rows = preview_object(
            source[2],
            source[3],
            source[4],
            source[5],
            table_name
        )

    else:

        columns, rows = preview_mssql_object(
            source[2],
            source[3],
            source[4],
            source[5],
            table_name
        )

    return render_template(
        "preview.html",
        table_name=table_name,
        columns=columns,
        rows=rows
    )
@app.route("/preview_destination/<table_name>")
def preview_destination(table_name):

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM destination_connections LIMIT 1"
    )

    destination = cursor.fetchone()

    conn.close()

    if destination[1] == "MYSQL":

        columns, rows = preview_object(
            destination[2],
            destination[3],
            destination[4],
            destination[5],
            table_name
        )

    else:

        columns, rows = preview_mssql_object(
            destination[2],
            destination[3],
            destination[4],
            destination[5],
            table_name
        )

    return render_template(
        "preview.html",
        table_name=table_name,
        columns=columns,
        rows=rows
    )

@app.route("/object_comparison", methods=["GET", "POST"])
def object_comparison():

    conn = get_connection()

    cursor = conn.cursor()

    source_objects = []

    destination_objects = []

    schema_errors = []

    sync_results = []

    summary = None

    cursor.execute(
        "SELECT * FROM source_connections LIMIT 1"
    )

    source = cursor.fetchone()

    cursor.execute(
        "SELECT * FROM destination_connections LIMIT 1"
    )

    destination = cursor.fetchone()

    if source and destination:

        source_db = source[5]

        destination_db = destination[5]

        if source[1] == "MYSQL":
            source_objs = get_mysql_objects(
                source[2],
                source[3],
                source[4],
                source_db
            )

        elif source[1] == "MSSQL":
            source_objs = get_mssql_objects(
                source[2],
                source[3],
                source[4],
                source_db
            )

        for obj in source_objs:

            if source[1] == "MYSQL":

                source_objects.append(

                    get_object_details(
                        source[2],
                        source[3],
                        source[4],
                        source_db,
                        obj[0],
                        obj[1]
                    )

                )


            elif source[1] == "MSSQL":

                source_objects.append(

                    get_mssql_object_details(
                        source[2],
                        source[3],
                        source[4],
                        source_db,
                        obj[0],
                        obj[1]
                )

                )

        if destination[1] == "MYSQL":
            dest_objs = get_mysql_objects(
                destination[2],
                destination[3],
                destination[4],
                destination_db
            )

        elif destination[1] == "MSSQL":
            dest_objs = get_mssql_objects(
                destination[2],
                destination[3],
                destination[4],
                destination_db
            )

        for obj in dest_objs:

            destination_objects.append(
                {
                    "name": obj[0],
                    "type": obj[1]
                }
            )

    if request.method == "POST":

        selected_objects = request.form.getlist(
            "selected_objects"
        )

        mappings = {}

        for dest_object in destination_objects:

            source_object = request.form.get(
                f"map_{dest_object['name']}"
            )

            if (
                source_object and
                source_object != "NO_MAPPING"
            ):

                if source[1] == "MYSQL":

                    source_type = get_object_type(
                        source[2],
                        source[3],
                        source[4],
                        source[5],
                        source_object
                    )

                elif source[1] == "MSSQL":

                    source_type = get_mssql_object_type(
                        source[2],
                        source[3],
                        source[4],
                        source[5],
                        source_object
                    )

                if destination[1] == "MYSQL":

                    destination_type = get_object_type(
                        destination[2],
                        destination[3],
                        destination[4],
                        destination[5],
                        dest_object["name"]
                    )

                elif destination[1] == "MSSQL":

                    destination_type = get_mssql_object_type(
                        destination[2],
                        destination[3],
                        destination[4],
                        destination[5],
                        dest_object["name"]
                    )

                if source[1] == "MYSQL":

                    source_schema = get_table_schema(
                        source[2],
                        source[3],
                        source[4],
                        source[5],
                        source_object
                    )

                else:

                    source_schema = get_mssql_table_schema(
                        source[2],
                        source[3],
                        source[4],
                        source[5],
                        source_object
                    )

                if destination[1] == "MYSQL":

                    destination_schema = get_table_schema(
                        destination[2],
                        destination[3],
                        destination[4],
                        destination[5],
                        dest_object["name"]
                    )

                else:

                    destination_schema = get_mssql_table_schema(
                        destination[2],
                        destination[3],
                        destination[4],
                        destination[5],
                        dest_object["name"]
                    )

                if source_type != destination_type:

                    schema_errors.append(
                        f"{source_object} -> {dest_object['name']} (TYPE MISMATCH)"
                    )

                elif source_schema != destination_schema:

                    print("SOURCE SCHEMA =", source_schema)
                    print("DESTINATION SCHEMA =", destination_schema)

                    schema_errors.append(
                        f"{source_object} -> {dest_object['name']} (SCHEMA MISMATCH)"
                    )

                else:

                    mappings[
                        dest_object["name"]
                    ] = source_object

        if schema_errors:

            conn.close()

            return render_template(
                "object_comparison.html",
                source_objects=source_objects,
                destination_objects=destination_objects,
                schema_errors=schema_errors,
                sync_results=[],
                summary=None,
                source_database=source[5],
                destination_database=destination[5]
            )

        unmapped_objects = []

        for source_object in selected_objects:

            mapped = False

            for mapped_source in mappings.values():

                if source_object == mapped_source:

                    mapped = True

                    break

            if not mapped:

                unmapped_objects.append(
                    source_object
                )

        replication_mappings = {}

        for destination_table, source_table in mappings.items():

            replication_mappings[
                source_table
            ] = destination_table

        for source_table in unmapped_objects:

            replication_mappings[
                source_table
            ] = "CREATE_NEW"

        try:

            sync_data = replicate_selected_objects(

                source[1],
                destination[1],

                source[2],
                source[3],
                source[4],
                source[5],

                destination[2],
                destination[3],
                destination[4],
                destination[5],

                selected_objects,
                replication_mappings
            )

        except Exception as e:

            schema_errors.append(
                str(e)
            )

            return render_template(
                "object_comparison.html",
                source_objects=source_objects,
                destination_objects=destination_objects,
                schema_errors=schema_errors,
                sync_results=[],
                summary=None,
                source_database=source[5],
                destination_database=destination[5]
            )

        cursor.execute(
            """
            INSERT INTO sync_jobs
            (
                frequency,
                last_run,
                status,
                source_database,
                destination_database,
                objects_synced,
                rows_inserted,
                rows_updated
            )
            VALUES
            (
                'MANUAL',
                NOW(),
                'SUCCESS',
                %s,
                %s,
                %s,
                %s,
                %s
            )
            """,
            (
                source[5],
                destination[5],
                sync_data["objects_synced"],
                sync_data["rows_inserted"],
                sync_data["rows_updated"]
            )
        )

        cursor.execute(
            """
            INSERT INTO audit_logs
            (
                username,
                activity,
                status
            )
            VALUES
            (
                %s,
                %s,
                %s
            )
            """,
            (
                session.get(
                    "username",
                    "admin"
                ),
                f"Replicated {source[5]} -> {destination[5]}",
                "SUCCESS"
            )
        )

        conn.commit()

        sync_results = sync_data["results"]

        summary = {

            "objects_selected":
            len(selected_objects),

            "objects_synced":
            sync_data["objects_synced"],

            "rows_inserted":
            sync_data["rows_inserted"],

            "rows_updated":
            sync_data["rows_updated"],

            "status":
            "SUCCESS"

        }

    conn.close()

    return render_template(
        "object_comparison.html",
        source_objects=source_objects,
        destination_objects=destination_objects,
        schema_errors=schema_errors,
        sync_results=sync_results,
        summary=summary,
        source_database=source[5],
        destination_database=destination[5]
    )

@app.route("/source_config", methods=["GET", "POST"])
def source_config():

    databases = []

    message = None

    conn = get_connection()

    cursor = conn.cursor()

    if request.method == "POST":

        db_type = request.form.get("db_type", "")
        server_ip = request.form.get("server_ip", "")
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        if "connect" in request.form:

            if db_type == "MYSQL":

                if test_mysql_connection(
                    server_ip,
                    username,
                    password
                ):

                    session["source_db_type"] = db_type
                    session["source_server_ip"] = server_ip
                    session["source_username"] = username
                    session["source_password"] = password

                    databases = get_mysql_databases(
                        server_ip,
                        username,
                        password
                    )

                    message = "MySQL connection successful."

                else:

                    message = "MySQL connection failed."

            elif db_type == "MSSQL":

                if test_mssql_connection(
                    server_ip,
                    username,
                    password
                ):

                    session["source_db_type"] = db_type
                    session["source_server_ip"] = server_ip
                    session["source_username"] = username
                    session["source_password"] = password

                    databases = get_mssql_databases(
                        server_ip,
                        username,
                        password
                    )

                    message = "MSSQL connection successful."

                else:

                    message = "MSSQL connection failed."

        elif "set_source" in request.form:

            database_name = request.form["database_name"]

            cursor.execute(
                "DELETE FROM source_connections"
            )

            cursor.execute(
                """
                INSERT INTO source_connections
                (
                    db_type,
                    server_ip,
                    username,
                    password,
                    database_name
                )
                VALUES
                (
                    %s,
                    %s,
                    %s,
                    %s,
                    %s
                )
                """,
                (
                    session["source_db_type"],
                    session["source_server_ip"],
                    session["source_username"],
                    session["source_password"],
                    database_name
                )
            )

            conn.commit()

            conn.close()

            return redirect(
                "/destination_config"
            )

    conn.close()

    return render_template(
        "source_config.html",
        databases=databases,
        message=message
    )


@app.route("/destination_config", methods=["GET", "POST"])
def destination_config():

    databases = []

    message = None

    conn = get_connection()

    cursor = conn.cursor()

    if request.method == "POST":

        db_type = request.form.get("db_type", "")
        server_ip = request.form.get("server_ip", "")
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        if "connect" in request.form:

            if db_type == "MYSQL":

                if test_mysql_connection(
                    server_ip,
                    username,
                    password
                ):

                    session["destination_db_type"] = db_type
                    session["destination_server_ip"] = server_ip
                    session["destination_username"] = username
                    session["destination_password"] = password

                    databases = get_mysql_databases(
                        server_ip,
                        username,
                        password
                    )

                    message = "MySQL connection successful."

                else:

                    message = "MySQL connection failed."

            elif db_type == "MSSQL":

                if test_mssql_connection(
                    server_ip,
                    username,
                    password
                ):

                    session["destination_db_type"] = db_type
                    session["destination_server_ip"] = server_ip
                    session["destination_username"] = username
                    session["destination_password"] = password

                    databases = get_mssql_databases(
                        server_ip,
                        username,
                        password
                    )

                    message = "MSSQL connection successful."

                else:

                    message = "MSSQL connection failed."

        elif "set_destination" in request.form:

            database_name = request.form["database_name"]

            cursor.execute(
                "DELETE FROM destination_connections"
            )

            cursor.execute(
                """
                INSERT INTO destination_connections
                (
                    db_type,
                    server_ip,
                    username,
                    password,
                    database_name
                )
                VALUES
                (
                    %s,
                    %s,
                    %s,
                    %s,
                    %s
                )
                """,
                (
                    session["destination_db_type"],
                    session["destination_server_ip"],
                    session["destination_username"],
                    session["destination_password"],
                    database_name
                )
            )

            conn.commit()

            conn.close()

            return redirect(
                "/object_comparison"
            )

    conn.close()

    return render_template(
        "destination_config.html",
        databases=databases,
        message=message
    )

@app.route("/", methods=["GET","POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        conn = get_connection()

        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT *
            FROM users
            WHERE username=%s
            AND password_hash=%s
            """,
            (
                username,
                password
            )
        )

        user = cursor.fetchone()

        conn.close()

        if user:
            session["username"] = user[1]
            session["role"] = user[3]
            return redirect("/dashboard")

        else:

            return render_template(
                "login.html",
                error="Invalid Username or Password"
            )

    return render_template(
        "login.html",
        error=None
    )


@app.route("/dashboard")
def dashboard():

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("SHOW DATABASES")

    databases = cursor.fetchall()

    system_dbs = [
        "information_schema",
        "mysql",
        "performance_schema",
        "sys",
        "replication_tool"
    ]

    connection_count = len(
        [
            db[0]
            for db in databases
            if db[0] not in system_dbs
        ]
    )

    cursor.execute(
        "SELECT COUNT(*) FROM sync_jobs"
    )

    sync_count = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COUNT(*) FROM audit_logs"
    )

    log_count = cursor.fetchone()[0]

    cursor.execute(
        """
        SELECT
            last_run,
            status,
            rows_inserted,
            rows_updated
        FROM sync_jobs
        ORDER BY job_id DESC
        LIMIT 1
        """
    )

    latest_sync = cursor.fetchone()

    conn.close()

    return render_template(
        "dashboard.html",
        connection_count=connection_count,
        sync_count=sync_count,
        log_count=log_count,
        latest_sync=latest_sync
    )

@app.route("/logs")
def logs():

    if session.get("role") != "ADMIN":
        return "Access Denied"

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM audit_logs"
    )

    logs = cursor.fetchall()

    conn.close()

    return render_template(
        "logs.html",
        logs=logs
    )

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/")

@app.route("/sync-history")
def sync_history():

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT *
        FROM sync_jobs
        ORDER BY job_id DESC
        """
    )

    jobs = cursor.fetchall()

    conn.close()

    return render_template(
        "sync_history.html",
        jobs=jobs
    )
@app.route("/explorer", methods=["GET","POST"])
def explorer():

    connections = get_databases()

    tables = []

    preview_rows = []
    preview_columns = []

    selected_database = None

    if request.method == "POST":

        selected_database = request.form["database"]

        tables = get_tables(
            selected_database
        )

        if "preview" in request.form:

            selected_table = request.form[
                "selected_table"
            ]

            preview_columns, preview_rows = preview_table(
                selected_database,
                selected_table
            )

    return render_template(
        "explorer.html",
        connections=connections,
        tables=tables,
        preview_rows=preview_rows,
        preview_columns=preview_columns,
        selected_database=selected_database
    )
if __name__ == "__main__":
    app.run(debug=True)