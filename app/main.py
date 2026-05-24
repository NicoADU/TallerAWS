import os
import boto3
import psycopg2
from fastapi import FastAPI, File, Form, UploadFile, HTTPException
from datetime import datetime
from mangum import Mangum

# ─── Configuración ────────────────────────────────────────────────────────────
AWS_REGION   = os.environ.get("AWS_REGION", "us-east-2")
S3_BUCKET    = os.environ.get("S3_BUCKET", "user-1036255983-ueia-so")
RDS_HOST     = os.environ.get("RDS_HOST", "ueia-so-db.chksq22ae6eb.us-east-2.rds.amazonaws.com")
RDS_PORT     = int(os.environ.get("RDS_PORT", 5432))
RDS_USER     = os.environ.get("RDS_USER", "adminuser")
RDS_PASSWORD = os.environ.get("RDS_PASSWORD", "TuPassword123!")
RDS_DB       = os.environ.get("RDS_DB", "imagesdb")

ALLOWED_CONTENT_TYPES = {"image/png", "image/jpeg"}
ALLOWED_EXTENSIONS    = {".png", ".jpg", ".jpeg"}

app = FastAPI(
    title="Image Storage API",
    description="Sube y consulta imágenes en S3 + RDS (PostgreSQL)",
    version="1.0.0",
)

# ─── Helpers ──────────────────────────────────────────────────────────────────

def get_db():
    return psycopg2.connect(
        host=RDS_HOST,
        port=RDS_PORT,
        user=RDS_USER,
        password=RDS_PASSWORD,
        dbname=RDS_DB,
    )

def get_s3():
    return boto3.client("s3", region_name=AWS_REGION)

def validate_image(file: UploadFile):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if file.content_type not in ALLOWED_CONTENT_TYPES or ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail=f"Formato no soportado: '{file.content_type}'. Solo se aceptan PNG y JPG/JPEG.",
        )

# ─── Startup: crear tabla si no existe ────────────────────────────────────────

@app.on_event("startup")
def create_table():
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS images (
                    id         SERIAL PRIMARY KEY,
                    usuario    VARCHAR(255) NOT NULL,
                    s3_path    VARCHAR(1024) NOT NULL,
                    created_at TIMESTAMP NOT NULL
                )
            """)
        conn.commit()
    finally:
        conn.close()

# ─── POST /upload ──────────────────────────────────────────────────────────────

@app.post("/upload", status_code=201)
async def upload_image(
    usuario: str = Form(...),
    file: UploadFile = File(...),
):
    validate_image(file)

    s3_key   = f"{usuario}/{file.filename}"
    contents = await file.read()

    s3 = get_s3()
    try:
        s3.put_object(
            Bucket=S3_BUCKET,
            Key=s3_key,
            Body=contents,
            ContentType=file.content_type,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al subir a S3: {str(e)}")

    now = datetime.utcnow()
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO images (usuario, s3_path, created_at) VALUES (%s, %s, %s)",
                (usuario, s3_key, now),
            )
        conn.commit()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al guardar en DB: {str(e)}")
    finally:
        conn.close()

    return {
        "message": "Imagen subida correctamente.",
        "usuario": usuario,
        "s3_path": s3_key,
        "created_at": now.isoformat(),
    }

# ─── GET /image ────────────────────────────────────────────────────────────────

@app.get("/image")
def get_image(usuario: str, imagen: str):
    conn = get_db()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT s3_path, created_at FROM images "
                "WHERE usuario = %s AND s3_path = %s "
                "ORDER BY created_at DESC LIMIT 1",
                (usuario, f"{usuario}/{imagen}"),
            )
            row = cur.fetchone()
    finally:
        conn.close()

    if not row:
        raise HTTPException(
            status_code=404,
            detail=f"No se encontró la imagen '{imagen}' para el usuario '{usuario}'.",
        )

    s3_path, created_at = row

    s3 = get_s3()
    try:
        presigned_url = s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": S3_BUCKET, "Key": s3_path},
            ExpiresIn=3600,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al generar URL: {str(e)}")

    return {
        "usuario": usuario,
        "imagen": imagen,
        "url": presigned_url,
        "created_at": created_at.isoformat(),
    }

# ─── Handler para AWS Lambda ───────────────────────────────────────────────────
handler = Mangum(app)
EOF
