import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL no está definida. Copia backend/.env.example a backend/.env "
        "y completa la URL de conexión."
    )

# pool_pre_ping: antes de entregar una conexión del pool, le hace un "SELECT 1"
# barato y la descarta/reconecta si ya no responde. Sin esto, una conexión que se
# quedó colgando (p. ej. el contenedor de Postgres se paró y volvió a arrancar
# mientras uvicorn seguía corriendo) se sigue dando por buena hasta que una query
# real choca con ella, lo que cuelga esa petición varios segundos (esperando el
# timeout de TCP) en vez de fallar o reconectar al momento.
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()