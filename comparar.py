
import sqlite3

# CONECTAR CON LA BASE ORIGINAL SQLITE
with sqlite3.connect("productos.db") as db:

    consulta = """
        SELECT id, Nombre, Categoria, Precio, Stock
        FROM PRODUCTOS
        WHERE id IN (1, 10, 20, 35, 50)
        ORDER BY id
    """

    productos = db.execute(consulta).fetchall()

    # MOSTRAR LOS CINCO PRODUCTOS
    for producto in productos:
        print(producto)
