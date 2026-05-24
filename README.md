# FastAPI Image Storage API — AWS

Aplicación FastAPI que permite subir y consultar imágenes almacenadas en **Amazon S3**, con metadatos en **Amazon RDS (PostgreSQL)**, contenida en Docker y desplegada en **AWS Lambda** desde **Amazon ECR**.

---

## Estructura del proyecto

```
Taller_SO_AWS/
├── app/
│   ├── __init__.py
│   └── main.py          # Código fuente de la API
├── Dockerfile           # Imagen para Lambda
├── requirements.txt
└── README.md
```

---

## Recursos AWS utilizados

| Recurso | Nombre |
|---------|--------|
| S3 Bucket | `user-1036255983-ueia-so` |
| RDS (PostgreSQL) | `ueia-so-db.chksq22ae6eb.us-east-2.rds.amazonaws.com` |
| ECR Repository | `724822233655.dkr.ecr.us-east-2.amazonaws.com/fastapi-image-api` |
| Lambda Function | `fastapi-image-api` |
| Región | `us-east-2` (Ohio) |

---

## URL pública

```
https://p3kx7mno2fzqavlr4uje.lambda-url.us-east-2.on.aws/
```

Documentación interactiva:
```
https://p3kx7mno2fzqavlr4uje.lambda-url.us-east-2.on.aws/docs
```

---

## Endpoints

### `POST /upload`

Sube una imagen (PNG o JPG/JPEG) para un usuario y la almacena en S3 registrando los metadatos en RDS.

**Form-data:**
| Campo | Tipo | Descripción |
|-------|------|-------------|
| `usuario` | string | Nombre del usuario |
| `file` | file | Imagen PNG o JPG/JPEG |

**Respuesta exitosa (201):**
```json
{
  "message": "Imagen subida correctamente.",
  "usuario": "nicolas",
  "s3_path": "nicolas/foto.png",
  "created_at": "2026-05-24T06:00:00"
}
```

**Errores:**
- `415` — Formato no soportado (solo PNG / JPG / JPEG)
- `500` — Error al subir a S3 o insertar en RDS

---

### `GET /image?usuario=&imagen=`

Consulta la base de datos y retorna una URL prefirmada de S3 válida por 1 hora.

**Query params:**
| Param | Descripción |
|-------|-------------|
| `usuario` | Nombre del usuario |
| `imagen` | Nombre del archivo |

**Respuesta exitosa (200):**
```json
{
  "usuario": "nicolas",
  "imagen": "foto.png",
  "url": "https://user-1036255983-ueia-so.s3.amazonaws.com/nicolas/foto.png?...",
  "created_at": "2026-05-24T06:00:00"
}
```

**Errores:**
- `404` — Usuario o imagen no encontrados

---

## Ejecución local

```bash
# Instalar dependencias
pip install -r requirements.txt

# Correr el servidor
uvicorn app.main:app --reload --port 8000
```

Documentación en: http://localhost:8000/docs

---

## Docker

```bash
# Construir
docker build --platform linux/amd64 -t fastapi-image-api .

# Correr localmente
docker run -p 9000:8080 \
  -e S3_BUCKET=user-1036255983-ueia-so \
  -e RDS_HOST=ueia-so-db.chksq22ae6eb.us-east-2.rds.amazonaws.com \
  -e RDS_USER=adminuser \
  -e RDS_PASSWORD=TuPassword123! \
  -e RDS_DB=imagesdb \
  fastapi-image-api
```

---

## Despliegue en AWS

### 1. Autenticarse con ECR
```bash
aws ecr get-login-password --region us-east-2 \
  | docker login --username AWS --password-stdin \
  724822233655.dkr.ecr.us-east-2.amazonaws.com
```

### 2. Build y push
```bash
docker build --platform linux/amd64 -t fastapi-image-api .

docker tag fastapi-image-api:latest \
  724822233655.dkr.ecr.us-east-2.amazonaws.com/fastapi-image-api:latest

docker push \
  724822233655.dkr.ecr.us-east-2.amazonaws.com/fastapi-image-api:latest
```

### 3. Crear función Lambda
Desde la consola AWS Lambda:
- Package type: **Container image**
- Image: `724822233655.dkr.ecr.us-east-2.amazonaws.com/fastapi-image-api:latest`
- Architecture: `x86_64`
- Execution role: `lambda-fastapi-role`
- Timeout: 30s / Memory: 512MB

### 4. Variables de entorno en Lambda
| Key | Value |
|-----|-------|
| `S3_BUCKET` | `user-1036255983-ueia-so` |
| `RDS_HOST` | `ueia-so-db.chksq22ae6eb.us-east-2.rds.amazonaws.com` |
| `RDS_USER` | `adminuser` |
| `RDS_PASSWORD` | `TuPassword123!` |
| `RDS_DB` | `imagesdb` |
| `AWS_REGION` | `us-east-2` |

---

## Tabla en RDS

Se crea automáticamente al iniciar la aplicación:

```sql
CREATE TABLE IF NOT EXISTS images (
    id         SERIAL PRIMARY KEY,
    usuario    VARCHAR(255) NOT NULL,
    s3_path    VARCHAR(1024) NOT NULL,
    created_at TIMESTAMP NOT NULL
);
```

---

## Organización de archivos en S3

```
s3://user-1036255983-ueia-so/
  nicolas/
    foto1.png
    foto2.jpg
  maria/
    perfil.jpeg
```

---

## Evidencia

Las capturas de pantalla y evidencia de cada punto del taller se encuentran documentadas en los archivos PDF adjuntos al repositorio, uno por cada punto desarrollado.