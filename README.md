# Plataforma de Gestión y Análisis de Datos Científicos

## 🎯 Objetivo del Proyecto

Este proyecto forma parte del **Trabajo Fin de Grado en Ingeniería Informática** de la Universidad Carlos III de Madrid.

Su objetivo es **diseñar, implementar y desplegar una plataforma web inteligente** para la **gestión, almacenamiento, visualización y análisis de datos científicos estructurados** generados por grupos de investigación.

En una primera fase, el proyecto se centra en el **desarrollo de un sistema ETL (Extract, Transform, Load)** robusto que permita:

- **Extract (Extracción)**: Importar datos desde hojas de cálculo (Excel) con validaciones básicas.
- **Load STG (Carga en Staging)**: Almacenar los datos crudos en un esquema de staging (`stg`) en PostgreSQL, manteniendo la estructura original del archivo.
- **Transform (Transformación)**: Aplicar validaciones, normalizaciones y limpiezas de datos según reglas de negocio definidas.
- **Load CORE (Carga en Producción)**: Insertar los datos transformados en un esquema core (`core`) basado en un diagrama Entidad-Relación (E/R) definido previamente.
- **Auditoría y Trazabilidad**: Mantener registro de todas las operaciones realizadas para garantizar la consistencia y recuperabilidad de los datos.

---

## 📋 Composición del Proyecto

```
app/
├── backend/                  # Código Python con el sistema ETL
│   ├── src/etl/             # Lógica del pipeline ETL
│   ├── src/app_api/         # API FastAPI para la interfaz web
│   │   ├── extract/         # Lectura de archivos Excel
│   │   ├── load_stg/        # Carga de datos al esquema staging
│   │   ├── transform/       # Validación y transformación de datos
│   │   ├── load_core/       # Carga al esquema de producción
│   │   ├── shared/          # Módulos compartidos (auditoría, etc.)
│   │   └── config.py        # Configuración centralizada
│   ├── tests/               # Tests del proyecto
│   └── pyproject.toml       # Definición de dependencias
├── frontend/                 # Aplicación React/Vite para visualización y carga
│   └── src/                  # Componentes, páginas y cliente API
├── db/                       # Scripts SQL de inicialización
│   └── init/
│       ├── 00_schemas.sql   # Creación de esquemas stg y core
│       └── 01_core.sql      # Definición de tablas y relaciones
├── data/
│   └── raw/                 # Directorio para archivos Excel de entrada
├── scripts/
│   └── etl_run.py          # Script ejecutable del pipeline
│   └── run_api.py          # Arranque local de la API FastAPI
├── docker-compose.yml       # Orquestación de servicios (PostgreSQL, etc.)
└── README.md               # Este archivo
```

---

## 🚀 Puesta en Marcha Local

### 1. Requisitos Previos

- **Docker y Docker Compose** instalados y funcionando
- **Python 3.11+** en tu máquina local (si quieres ejecutar ETL sin Docker)
- **psql** (cliente PostgreSQL) para consultar la base de datos

En Windows, puedes instalar PostgreSQL desde [postgresql.org](https://www.postgresql.org/download/windows/) que incluye `psql`.

### 2. Levantar los Servicios

Desde la raíz del proyecto (`app/`), ejecuta:

```bash
docker compose up -d
```

Esto iniciará automáticamente:
- **PostgreSQL** en `localhost:5432`
- **Base de datos `etl_db`** con esquemas `stg` (staging) y `core` (producción)

Verifica que los contenedores estén corriendo:

```bash
docker compose ps
```

Deberías ver PostgreSQL en estado `Up`.

### 3. Instalar Dependencias de Desarrollo (Opcional, si ejecutas localmente)

Si planeas ejecutar el ETL desde tu máquina local sin Docker:

```bash
pip install -e backend[dev]
```

---

## 🔄 Ejecutando el ETL

### Con Docker (Recomendado)

```bash
docker compose exec db python scripts/etl_run.py --file data/raw/tu_archivo.xlsx
```

O con todas las etapas (incluyendo transformación y carga en `core`):

```bash
docker compose exec db python scripts/etl_run.py --file data/raw/tu_archivo.xlsx --execute-core
```

### Localmente (Requiere PostgreSQL corriendo)

```bash
python scripts/etl_run.py --file data/raw/tu_archivo.xlsx
```

## 🌐 Arquitectura Web Inicial

La aplicación web se divide ahora en dos capas:

1. **Backend API (`backend/src/app_api`)**
   - Expone endpoints FastAPI para consultar datos del esquema `core`
   - Reutiliza la lógica ETL existente para la carga de Excel desde la interfaz
   - Primeros endpoints implementados:
     - `GET /health`
     - `GET /api/publications`
     - `GET /api/publications/stats/types`
     - `GET /api/publications/stats/years`
     - `POST /api/uploads/excel`

2. **Frontend (`frontend/`)**
   - Aplicación React + Vite
   - Navegación por pestañas
   - Primera vista para `Publicaciones`
   - Zona drag and drop para importar Excel

### Arranque local del prototipo web

Instalar dependencias del backend:

```bash
pip install -e backend[dev]
```

Arrancar la API:

```bash
python scripts/run_api.py
```

Instalar dependencias del frontend:

```bash
cd frontend
npm install
```

Arrancar el frontend:

```bash
npm run dev
```

## Docker Depliegue

La aplicacion ya puede desplegarse completamente con Docker usando tres servicios:

1. `db`: PostgreSQL con los scripts de inicializacion de `db/init`
2. `api`: FastAPI con acceso al esquema `core` y reutilizacion del ETL
3. `frontend`: React compilado y servido con `nginx`, incluyendo proxy a `/api`

### Construir y arrancar todo

Desde la raiz de `app/`:

```powershell
.\scripts\docker_up.ps1 -NoBuild
```

Ese script intenta primero levantar el despliegue con imagenes desde `docker.io`. Si el registry principal falla por conectividad o resolucion, reintenta automaticamente con `mirror.gcr.io`.

Si prefieres usar Docker Compose directamente, sigue estando disponible, pero en ese caso no hay fallback automatico de registry.

### URLs de acceso

- Frontend: `http://localhost:8080`
- API FastAPI: `http://localhost:8000`
- Healthcheck API: `http://localhost:8000/health`
- PostgreSQL: `localhost:5432`

### Parar el despliegue

```bash
docker compose down
```

### Reconstruir si cambias backend o frontend

```powershell
.\scripts\docker_up.ps1
```

### Ver logs

```bash
docker compose logs -f api
docker compose logs -f frontend
docker compose logs -f db
```

### Cargar datos iniciales dentro del despliegue Docker

Si ya tienes los contenedores levantados y quieres cargar el Excel inicial en la base:

```bash
docker compose exec api python /app/scripts/etl_run.py --file /app/data/raw/data.xlsx
```

### Reinicio limpio para demo

Para dejar la demo en un estado reproducible desde cero:

```powershell
.\scripts\reset_demo.ps1
```

## Asistente IA hibrido

La plataforma incluye ahora un asistente conversacional integrado en el dashboard con una arquitectura hibrida:

- `Text-to-SQL` seguro para agregados, rankings, filtros, comparativas y tendencias sobre PostgreSQL.
- `RAG` semantico persistido en `data/ai_index` para recuperar contexto textual de publicaciones, proyectos, informes, premios, actividades, propiedades y TFEs.
- Sintesis final del LLM usando resultados SQL, contexto recuperado y catalogo del esquema `core`.

### Endpoints nuevos

- `POST /api/assistant/chat`
- `POST /api/assistant/reindex`
- `GET /api/assistant/status`

### Variables de entorno nuevas

Define estas variables en el backend o en `docker-compose`:

```env
OPENAI_API_KEY=...
OPENAI_CHAT_MODEL=gpt-4.1-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
AI_INDEX_DIR=/app/data/ai_index
AI_AUTO_REINDEX_ON_UPLOAD=true
AI_SQL_TIMEOUT_MS=5000
AI_SQL_DEFAULT_LIMIT=50
AI_SQL_MAX_LIMIT=200
AI_RETRIEVAL_DEFAULT_K=8
```

### Reconstruir el indice

Con la aplicacion levantada:

```bash
curl -X POST http://localhost:8000/api/assistant/reindex
```

El indice tambien puede regenerarse desde el drawer del asistente y, si `AI_AUTO_REINDEX_ON_UPLOAD=true`, se relanza automaticamente tras `POST /api/uploads/excel` y `POST /api/uploads/manual`.

### Probar el asistente

1. Levanta el stack con `docker compose up --build`.
2. Carga datos en la plataforma si la base esta vacia.
3. Reconstruye el indice con `POST /api/assistant/reindex`.
4. Abre `http://localhost:8080`, entra al dashboard y pulsa `Asistente IA`.
5. Haz preguntas como `Que autor tiene mas publicaciones?` o `Resume la actividad de divulgacion mas reciente`.

### Tests relacionados

```bash
.venv\Scripts\python.exe -m pytest backend/tests/test_assistant_sql_validator.py backend/tests/test_assistant_mode_selector.py backend/tests/test_assistant_documents.py backend/tests/test_assistant_router.py backend/tests/test_uploads_manual.py
```

Ese script hace lo siguiente:

1. `docker compose down -v`
2. ejecuta `.\scripts\docker_up.ps1` para intentar `docker.io` y, si falla el registry, reintentar con `mirror.gcr.io`
3. espera a que la API responda en `http://127.0.0.1:8000/health`
4. recarga el fichero inicial `data/raw/data.xlsx` en la base

Opciones disponibles:

```powershell
.\scripts\reset_demo.ps1 -LoadSample:$false
.\scripts\reset_demo.ps1 -SampleFile "/app/data/raw/otro_fichero.xlsx"
```

### Flujo recomendado para defensa o demo

1. Ejecutar `.\scripts\reset_demo.ps1`
2. Abrir `http://localhost:8080`
3. Verificar `http://localhost:8000/health`
4. Probar la vista de publicaciones
5. Probar la importacion de Excel desde la interfaz

**Parámetros disponibles:**
- `--file` (requerido): Ruta al archivo Excel
- `--skip-core`: Salta la carga en esquema `core` (solo carga en `stg`)
- `--execute-core`: Ejecuta todas las fases incluyendo transformación y carga en `core`

**Ejemplo completo:**

```bash
python scripts/etl_run.py --file data/raw/demo.xlsx --execute-core
```

---

## 🔍 Verificando la Base de Datos con PostgreSQL

### Conectarse a la Base de Datos

Los nombres y credenciales usados por defecto en el proyecto (tal y como se especifican en el trabajo) son:

- **Usuario**: `postgres`
- **Contraseña**: `postgres` (puede cambiarse estableciendo `POSTGRES_PASSWORD`)
- **Base de datos**: `etl_db` (configurada vía `POSTGRES_DB`)
- **Puerto**: `5432` (variable `POSTGRES_PORT`)

Estos valores se exportan al contenedor mediante un fichero `.env` en la raíz del proyecto o directamente en el entorno del shell. Ejemplo de `.env`:

```ini
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=etl_db
POSTGRES_PORT=5432
```

Con los servicios arrancados, hay dos formas de conectarse según prefieras:

*Desde tu máquina (si tienes `psql` instalado):*

```bash
psql -h localhost -p 5432 -U postgres -d etl_db
```

Cuando se te pida la contraseña, ingresa: `postgres`.

*Dentro del contenedor Postgres (útil si no tienes cliente en el host):*

```bash
docker exec -it uc3m-research-db psql -U alejandro -d db
```

En este segundo ejemplo se usa el usuario `alejandro` y la base de datos `db`, que son los valores que tú empleas en tu entorno. Ajusta el nombre de usuario y de la base de datos según la configuración real. Una vez conectado verás el prompt de `psql` correspondiente al esquema usado.

> ⚠️ Si cambias los valores en `.env`, asegúrate de reiniciar los contenedores para que Docker Compose los lea de nuevo: `docker compose down && docker compose up -d`.

### Comandos Útiles para Verificación

#### **Listar todos los esquemas:**
```sql
\dn
```

#### **Listar tablas del esquema de staging (stg):**
```sql
\dt stg.*
```

#### **Listar tablas del esquema core:**
```sql
\dt core.*
```

#### **Ver estructura de una tabla específica:**
```sql
\d stg.nombre_tabla
```

Ejemplo:
```sql
\d stg.investigadores
```

#### **Contar registros en una tabla:**
```sql
SELECT COUNT(*) FROM stg.investigadores;
```

#### **Ver los primeros 10 registros:**
```sql
SELECT * FROM stg.investigadores LIMIT 10;
```

#### **Ver columnas y tipos de datos:**
```sql
\d+ core.tabla_principal
```

#### **Ver estadísticas de carga (auditoría):**
Si el sistema registra auditoría:
```sql
SELECT * FROM shared.audit_log ORDER BY execution_date DESC LIMIT 20;
```

#### **Salir de psql:**
```sql
\q
```

---

### Ejemplo Completo de Verificación Post-ETL

```bash
# Conectar a la base de datos
psql -h localhost -U postgres -d etl_db

# Dentro de psql, ejecutar:
\dt stg.*
SELECT COUNT(*) as "Registros en stg.investigadores" FROM stg.investigadores;

\dt core.*
SELECT COUNT(*) as "Registros en core.investigadores" FROM core.investigadores;

# Ver esquema de una tabla
\d core.investigadores
```

---

## 🏗️ Arquitectura del Sistema ETL

El pipeline ETL sigue un flujo de transformación en 4 etapas:

1. **Extract**: Lee el archivo Excel usando `extract/excel_reader.py`
2. **Load STG**: Carga datos crudos al esquema `stg` con `load_stg/writer.py`
3. **Transform**: Aplica validaciones y normalizaciones con `transform/validators.py`
4. **Load CORE**: Carga datos transformados al esquema `core` con `load_core/loader.py`

La auditoría se registra en cada etapa para garantizar trazabilidad completa.

---

## 📝 Estructura de Configuración

La configuración centralizada está en `backend/src/etl/config.py` y contiene:
- Credenciales de base de datos
- Rutas de archivos
- Parámetros de validación
- Configuración de esquemas (`stg` y `core`)

---

## 🛑 Detener los Servicios

```bash
docker compose down
```

Para eliminar también los volúmenes (datos de la base de datos):

```bash
docker compose down -v
```

---

## 📞 Notas Importantes

- Los archivos Excel de entrada deben colocarse en `data/raw/`
- Los esquemas `stg` y `core` se crean automáticamente al iniciar PostgreSQL
- Cada ejecución del ETL añade nuevos registros sin eliminar los anteriores (comportamiento append)
- Los logs de ejecución se mantienen en las tablas de auditoría para debugging
