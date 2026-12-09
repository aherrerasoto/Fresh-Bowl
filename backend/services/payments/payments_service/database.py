from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Conexión independiente
from payments_service.config import settings

connect_args = {}

if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

# Motor de base de datos
engine = create_engine(settings.DATABASE_URL, connect_args=connect_args)

# Sesiones
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# Gestión de conexiones
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
