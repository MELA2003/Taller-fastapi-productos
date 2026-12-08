from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware

from fastapi import FastAPI, HTTPException
from sqlmodel import SQLModel, Session, create_engine, Field, select


from sqlalchemy import func

import os
import psycopg
from dotenv import load_dotenv

load_dotenv()


#-------------------------------
#conexion a SQLite Base de datos
#-------------------------------
conexion = "sqlite:///tienda.db"
engine = create_engine(
    conexion, 
    connect_args={"check_same_thread": False}
)

# CREAR LAS TABLAS AL INICIAR LA APP DE FASTAPI
@asynccontextmanager
async def iniciar_base_datos(app: FastAPI):
    SQLModel.metadata.create_all(engine)
    yield

# CREAR LA APP DE FASTAPI
app = FastAPI(
    title="Taller FastAPI",
    description="Administrar un inventario de 50 productos",
    lifespan=iniciar_base_datos
)


# PERMITIR QUE ANGULAR CONSULTE FASTAPI
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:4200",
        "http://127.0.0.1:4200"
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)


#-------------------
# TABLA DE PRODUCTOS
#-------------------
class Productos(SQLModel, table=True):
    __tablename__ = "PRODUCTOS"

    id: int | None = Field(default=None, primary_key=True)
    Nombre: str
    Categoria: str
    Precio: float
    Stock: int

# CREAR Y ACTUALIZAR PRODUCTOS (SWAGGER)
class CrearProductos(SQLModel):
    Nombre: str = Field(min_length=1)
    Categoria: str = Field(min_length=1)
    Precio: float = Field(gt=0)
    Stock: int = Field(ge=0)

# MODELO PARA CREAR PRODUCTOS EN POSTGRESQL
class CrearProductoPostgreSQL(CrearProductos):
    id: int = Field(gt=0)

#-----------------------
#Crear CRUD de productos
#-----------------------

# CREAR  PRODUCTOS
@app. post("/productos", status_code=201)
def crear_producto(datos: CrearProductos):

    with Session(engine) as db:

        # EVITAR DUPLICADOS DE PRODUCTOS
        existente = db.exec(
            select(Productos).where(Productos.Nombre == datos.Nombre)
        ).first()

        if existente is not None:
            raise HTTPException(
                status_code=409,
                detail="El producto ya existe"
            )

        nuevo_producto = Productos(
            Nombre=datos.Nombre,
            Categoria=datos.Categoria,
            Precio=datos.Precio,
            Stock=datos.Stock
            )

        db.add(nuevo_producto)
        db.commit()
        db.refresh(nuevo_producto)

        return {"mensaje": "Producto creado exitosamente"}

# CONSULTAR TODOS LOS PRODUCTOS
@app. get("/productos", response_model=list[Productos])
def consultar_productos():
    with Session(engine) as db:
        consulta = select(Productos)
        productos = db.exec(consulta).all()

        return productos

# CONSULTAR PRODUCTO POR ID
@app. get("/productos/{id}")
def consultar_producto(id: int):
    with Session(engine) as db:
        producto = db.get(Productos, id)
    
        if producto is None:
            raise HTTPException(
                status_code=404,
                detail="Producto no encontrado"
            )
    
        return producto

#ACTUALIZAR PRODUCTO POR ID
@app. put("/productos/{id}")
def actualizar_producto(id: int, datos: CrearProductos):
    with Session(engine) as db:
        producto = db.get(Productos, id)
    
        if producto is None:
            raise HTTPException(
                status_code=404,
                detail="Producto no encontrado"
            )
        producto.Nombre = datos.Nombre
        producto.Categoria = datos.Categoria
        producto.Precio = datos.Precio
        producto.Stock = datos.Stock

        db.add(producto)    
        db.commit()
        db.refresh(producto) 
    
        return producto  

#ELIMINAR PRODUCTO POR ID
@app. delete("/productos/{id}")
def eliminar_producto(id: int):

    with Session(engine) as db:
        producto = db.get(Productos, id)

        if producto is None:
            raise HTTPException(
                status_code=404,
                detail="Producto no encontrado"
            )

        db.delete(producto)
        db.commit()

    return {"mensaje": "Producto eliminado exitosamente"}

# 11. RUTA PRINCIPAL
@app.get("/")
def inicio():
    return {"mensaje": "Bienvenido a la API de productos"}

#------------------------------------
# CONSULTAR PRODUCTO CON MAYOR PRECIO
@app.get("/reportes/producto-mas-caro")
def producto_mas_caro():
    with Session(engine) as db:
        consulta = select(Productos).order_by(Productos.Precio.desc())
        producto = db.exec(consulta).first()

        if producto is None:
            raise HTTPException(
                status_code=404,
                detail="No hay productos registrados"
            )

        return producto

# CONSULTAR PRODUCTO CON MENOR PRECIO
@app.get("/reportes/producto-mas-barato")
def producto_mas_barato():
    with Session(engine) as db:
        consulta = select(Productos).order_by(Productos.Precio.asc())
        producto = db.exec(consulta).first()

        if producto is None:
            raise HTTPException(
                status_code=404,
                detail="No hay productos registrados"
            )

        return producto

# CONSULTAR PRODUCTOS CON STOCK INFERIOR A 5
@app.get("/reportes/stock-bajo")
def consultar_stock_bajo():
    with Session(engine) as db:
        consulta = select(Productos).where(Productos.Stock < 5)
        productos = db.exec(consulta).all()

        return productos


# CALCULAR EL VALOR TOTAL DEL INVENTARIO
@app.get("/reportes/valor-inventario")
def valor_inventario():

    with Session(engine) as db:

        consulta = select(
            func.sum(Productos.Precio * Productos.Stock)
        )

        total = db.exec(consulta).one()

        if total is None:
            total = 0

        return {
            "valor_total_inventario": round(total, 2)
        }

# CONTAR PRODUCTOS POR CATEGORIA
@app.get("/reportes/productos-por-categoria")
def productos_por_categoria():

    with Session(engine) as db:

        consulta = select(
            Productos.Categoria,
            func.count(Productos.id)
        ).group_by(Productos.Categoria)

        resultados = db.exec(consulta).all()

        return [
            {
                "Categoria": categoria,
                "Cantidad": cantidad
            }
            for categoria, cantidad in resultados
        ]

#----------------------------------
# COMPROBAR CONEXION CON POSTGRESQL
@app.get("/postgresql/conexion")
def comprobar_postgresql():

    try:
        with psycopg.connect(
            host=os.getenv("PGHOST"),
            port=os.getenv("PGPORT"),
            dbname=os.getenv("PGDATABASE"),
            user=os.getenv("PGUSER"),
            password=os.getenv("PGPASSWORD")
        ) as conexion_pg:

            with conexion_pg.cursor() as cursor:

                cursor.execute(
                    "SELECT COUNT(*) FROM productos"
                )

                total = cursor.fetchone()[0]

                return {
                    "mensaje": "Conexion exitosa con PostgreSQL",
                    "total_productos": total
                }

    except psycopg.Error:
        raise HTTPException(
            status_code=503,
            detail="No se pudo conectar o consultar PostgreSQL"
        )

#----------------------------------------
# CONSULTAR PRODUCTO POR ID EN POSTGRESQL
@app.get("/postgresql/productos/{id}")
def consultar_producto_postgresql(id: int):

    try:
        with psycopg.connect(
            host=os.getenv("PGHOST"),
            port=os.getenv("PGPORT"),
            dbname=os.getenv("PGDATABASE"),
            user=os.getenv("PGUSER"),
            password=os.getenv("PGPASSWORD")
        ) as conexion_pg:

            with conexion_pg.cursor() as cursor:

                cursor.execute("""
                    SELECT id, nombre, categoria, precio, stock
                    FROM productos
                    WHERE id = %s
                """, (id,))

                producto = cursor.fetchone()

                if producto is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Producto no encontrado"
                    )

                return {
                    "id": producto[0],
                    "Nombre": producto[1],
                    "Categoria": producto[2],
                    "Precio": float(producto[3]),
                    "Stock": producto[4]
                }

    except psycopg.Error:
        raise HTTPException(
            status_code=503,
            detail="Error al consultar PostgreSQL"
        )


# REGISTRAR PRODUCTO EN POSTGRESQL
@app.post("/postgresql/productos", status_code=201)
def crear_producto_postgresql(datos: CrearProductoPostgreSQL):

    try:
        with psycopg.connect(
            host=os.getenv("PGHOST"),
            port=os.getenv("PGPORT"),
            dbname=os.getenv("PGDATABASE"),
            user=os.getenv("PGUSER"),
            password=os.getenv("PGPASSWORD")
        ) as conexion_pg:

            with conexion_pg.cursor() as cursor:

                cursor.execute("""
                    INSERT INTO productos
                    (id, nombre, categoria, precio, stock)
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    datos.id,
                    datos.Nombre,
                    datos.Categoria,
                    datos.Precio,
                    datos.Stock
                ))

        return {
            "mensaje": "Producto registrado en PostgreSQL",
            "id": datos.id
        }

    except psycopg.errors.UniqueViolation:
        raise HTTPException(
            status_code=409,
            detail="El ID o nombre del producto ya existe"
        )

    except psycopg.Error:
        raise HTTPException(
            status_code=503,
            detail="Error al registrar el producto"
        )



# ==========================================
# DEPENDENCIAS DEL PROYECTO
# ==========================================

# FastAPI: permite crear la API REST.
# Uvicorn: servidor para ejecutar FastAPI.
# SQLModel: permite trabajar con SQLite.
# Psycopg: permite conectarse a PostgreSQL.

# INSTALAR LAS DEPENDENCIAS
# python -m pip install fastapi uvicorn sqlmodel psycopg[binary]

# EJECUTAR FASTAPI
# python -m uvicorn main:app --reload

# ABRIR SWAGGER
# http://127.0.0.1:8000/docs

# BASE DE DATOS
# SQLite: tienda.db

