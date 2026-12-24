import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv(override=True)


def connect_db():
    connection = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", 4000)),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
        ssl_ca="isrgrootx1.pem",
        ssl_verify_cert=True
    )

    # Set Malaysia timezone (UTC+8) for this connection
    cursor = connection.cursor()
    cursor.execute("SET time_zone = '+08:00'")
    cursor.close()

    return connection


print("DB HOST:", os.getenv("DB_HOST"))
print("DB USER:", os.getenv("DB_USER"))
print("DB PASSWORD LOADED:", bool(os.getenv("DB_PASSWORD")))