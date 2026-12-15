import mysql.connector

connection = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Rishu@12",
    database="socialmedia_db",
    port=3306
)

cursor = connection.cursor()

with open("backend/database/schema.sql", "r") as file:
    sql_script = file.read()

for statement in sql_script.split(";"):
    statement = statement.strip()

    if statement:
        cursor.execute(statement)

connection.commit()

print("All MySQL tables created successfully!")

cursor.close()
connection.close()