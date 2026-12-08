
import os
import sqlite3
import psycopg

from pathlib import Path
from dotenv import load_dotenv

# CARGAR CONFIGURACION DE POSTGRESQL
load_dotenv()

# UBICACION DEL RESPALDO ORIGINAL DE SQLITE
archivo = Path(__file__).resolve().parent / "productos.db"

if not archivo.exists():
    raise FileNotFoundError("No se encontro productos.db")

# 1. CONSULTAR LOS 50 PRODUCTOS EN SQLITE
with sqlite3.connect(archivo) as sqlite:

    productos = sqlite.execute("""
        SELECT id, Nombre, Categoria, Precio, Stock
        FROM PRODUCTOS
        ORDER BY id
    """).fetchall()

# VERIFICAR LA CANTIDAD ORIGINAL
if len(productos) != 50:
    raise ValueError(
        f"Se esperaban 50 productos, pero hay {len(productos)}"
    )

print("Productos encontrados en SQLite:", len(productos))

# 2. CONECTAR CON POSTGRESQL
with psycopg.connect(
    host=os.getenv("PGHOST"),
    port=os.getenv("PGPORT"),
    dbname=os.getenv("PGDATABASE"),
    user=os.getenv("PGUSER"),
    password=os.getenv("PGPASSWORD")
) as postgres:

    with postgres.cursor() as cursor:

        # COMPROBAR QUE LA TABLA DESTINO ESTE VACIA
        cursor.execute("SELECT COUNT(*) FROM productos")

        if cursor.fetchone()[0] != 0:
            raise ValueError(
                "PostgreSQL ya contiene productos"
            )

        # 3. INSERTAR LOS PRODUCTOS
        for id, nombre, categoria, precio, stock in productos:

            cursor.execute("""
                INSERT INTO productos
                (id, nombre, categoria, precio, stock)
                VALUES (%s, %s, %s, %s, %s)
            """, (id, nombre, categoria, precio, stock))

        # 4. COMPROBAR LA MIGRACION
        cursor.execute("SELECT COUNT(*) FROM productos")
        total = cursor.fetchone()[0]

        print("Productos migrados a PostgreSQL:", total)

print("Migracion finalizada")
