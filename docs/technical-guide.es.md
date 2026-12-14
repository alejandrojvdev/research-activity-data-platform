> **Nota para la versión pública.** La [muestra sintética](research-demo.xlsx) permite probar la lectura y la validación del Excel. El despliegue completo descrito en la guía original requiere el esquema de PostgreSQL de `db/init/01_core.sql`, que no está incluido en esta versión. El script de reinicio elimina los volúmenes de Docker. Para probar los datos sin modificar una base de datos, sigue el [inicio rápido](../README.md).

# Plataforma de Gestion y Analisis de Datos Cientificos

## Resumen

Este repositorio implementa una plataforma web para:

- importar datos cientificos desde Excel o formularios manuales,
- validarlos y transformarlos con un pipeline ETL,
- almacenarlos en PostgreSQL con un modelo `stg` + `core`,
- exponerlos mediante una API FastAPI,
- visualizarlos en un dashboard React orientado a consulta,
- gestionar operaciones administrativas desde una vista separada,
- y consultarlos con un asistente IA hibrido basado en `Text-to-SQL` + `RAG`.

El proyecto forma parte de un TFG de Ingenieria Informatica orientado a la gestion de datos de investigacion para el grupo HULAT / UC3M.

---

## Tabla de contenidos

- [1. Objetivo del proyecto](#1-objetivo-del-proyecto)
- [2. Capacidades principales](#2-capacidades-principales)
- [3. Arquitectura seguida](#3-arquitectura-seguida)
- [4. Vista general del sistema](#4-vista-general-del-sistema)
- [5. Componentes y responsabilidades](#5-componentes-y-responsabilidades)
- [6. Modelo de datos](#6-modelo-de-datos)
- [7. Flujos principales](#7-flujos-principales)
- [8. Estructura del repositorio](#8-estructura-del-repositorio)
- [9. Backend y ETL](#9-backend-y-etl)
- [10. Frontend](#10-frontend)
- [11. API expuesta](#11-api-expuesta)
- [12. Asistente IA hibrido](#12-asistente-ia-hibrido)
- [13. Configuracion](#13-configuracion)
- [14. Despliegue local sin Docker](#14-despliegue-local-sin-docker)
- [15. Despliegue con Docker](#15-despliegue-con-docker)
- [16. Operaciones utiles](#16-operaciones-utiles)
- [17. Verificacion de base de datos](#17-verificacion-de-base-de-datos)
- [18. Testing](#18-testing)
- [19. Decisiones y limites actuales](#19-decisiones-y-limites-actuales)

---

## 1. Objetivo del proyecto

El objetivo de la plataforma es centralizar la gestion y explotacion de datos cientificos estructurados de un grupo de investigacion.

El sistema esta pensado para cubrir tres necesidades a la vez:

1. ingestion y saneamiento de datos,
2. consulta analitica sobre datos normalizados,
3. acceso visual y conversacional para usuarios no tecnicos.

La idea central del proyecto es separar claramente:

- el dato crudo importado,
- el dato validado y normalizado,
- la capa de consulta,
- y la capa de presentacion.

---

## 2. Capacidades principales

### Importacion y calidad del dato

- Carga de ficheros Excel con varias hojas de dominio.
- Carga manual mediante formularios web desde la vista administrativa.
- Registro de auditoria de cada carga en `stg.load_audit`.
- Validaciones por hoja antes de insertar en `core`.
- Normalizacion de nombres de personal investigador.
- Deteccion y revision manual de posibles duplicados de autores desde la vista administrativa.

### Persistencia y consulta

- Esquema `stg` para staging flexible.
- Esquema `core` normalizado para explotacion.
- Consultas agregadas para dashboard por dominio.
- Endpoint preparado para eliminacion de publicaciones.

### Analitica y asistencia

- Dashboard por pestanas: publicaciones, autores, proyectos, patentes y marcas, informes, divulgacion y formacion, premios y TFEs.
- Asistente IA integrado en el frontend.
- Modo SQL para preguntas agregadas y cuantitativas.
- Modo RAG para preguntas semanticas o descriptivas.
- Modo hibrido para combinar resultados SQL y contexto textual.

### Vista administrativa

- Acceso desde el dashboard con el boton `Ver vista admin`, una vez autenticado el usuario.
- Ruta ligera `index.html#admin`, sin integracion real con RBAC para no ampliar el alcance del TFG.
- Panel unico de acciones administrativas que abre cada operacion en un modal.
- Acciones disponibles: revision de duplicados, importacion de datos, reindexado del asistente IA, gestion visual de usuarios/accesos, auditoria visual de cargas y diseno futuro de borrados/recuperacion.
- Reutilizacion de endpoints y componentes ya existentes: no duplica logica de backend.

---

## 3. Arquitectura seguida

El proyecto sigue una **arquitectura en capas dentro de un monolito modular**.

### Patron principal

- **Presentacion**: React + Vite.
- **API / aplicacion**: FastAPI.
- **Dominio y logica de negocio**: modulos Python del ETL y servicios del asistente.
- **Persistencia**: PostgreSQL y ChromaDB persistente en disco.

### Caracteristicas arquitectonicas

- **Modular monolith**: todo vive en un unico repositorio y se despliega como un conjunto pequeno de servicios, pero la logica esta separada en modulos bien definidos.
- **Pipeline ETL clasico**: `Extract -> Load STG -> Validate/Transform -> Load CORE`.
- **Backend-for-frontend**: la API expone exactamente los agregados que consume el dashboard.
- **Hybrid AI architecture**: el asistente no responde solo con RAG ni solo con SQL; decide dinamicamente el modo segun la pregunta.

### Lo importante para entender el sistema

- `stg` no es el modelo final: es una capa flexible para guardar la estructura importada casi tal cual.
- `core` si es el modelo final de consulta.
- la API no reimplementa toda la logica: reutiliza el ETL y consulta directamente `core`.
- el frontend es deliberadamente fino: consume endpoints ya preparados.
- el asistente IA se apoya en el modelo `core`, no en tablas arbitrarias.

---

## 4. Vista general del sistema

```mermaid
flowchart LR
    U[Usuario] --> F[Frontend React/Vite]
    F -->|HTTP /api| A[FastAPI]
    A -->|consultas e inserciones| P[(PostgreSQL)]
    A -->|reindex/chat| O[OpenAI API]
    A -->|embeddings y documentos| C[(Indice Chroma persistente)]
    E[Excel / Formulario manual] --> A
    A -->|ETL| P
```

### Vista de despliegue

```mermaid
flowchart TB
    subgraph Docker Compose
        DB[db\nPostgreSQL]
        API[api\nFastAPI + ETL]
        FE[frontend\nNginx + build React]
    end

    Browser[Navegador] --> FE
    FE -->|proxy /api y /health| API
    API --> DB
    API --> AI[OpenAI API]
    API --> IDX[data/ai_index]
```

---

## 5. Componentes y responsabilidades

### 5.1 Base de datos

- **PostgreSQL** es la base transaccional principal.
- Tiene dos esquemas de interes:
  - `stg`: staging y auditoria.
  - `core`: modelo normalizado consumido por la API y el asistente.

### 5.2 ETL

El ETL vive en `backend/src/etl` y es el nucleo de negocio del proyecto.

- `extract/excel_reader.py`: carga hojas conocidas del Excel a `DataFrame`.
- `load_stg/writer.py`: crea tablas staging dinamicamente e inserta datos crudos.
- `transform/validators.py`: aplica reglas por hoja y marca incidencias.
- `load_core/loader.py`: normaliza, deduplica, busca existentes e inserta en `core`.
- `shared/audit.py`: registra el ciclo de carga.
- `import_schema.py`: describe formularios manuales equivalentes a las hojas Excel.

### 5.3 API

La API vive en `backend/src/app_api`.

- `main.py`: crea la app FastAPI, registra routers, CORS y bootstrap.
- `db.py`: abre conexiones y crea indices auxiliares al arrancar.
- `routers/`: expone endpoints de salud, dashboard, autores, uploads y asistente.
- `services/assistant/`: encapsula la logica del asistente IA.

### 5.4 Frontend

El frontend vive en `frontend/src`.

- `App.tsx`: define pantalla de login simple, dashboard por pestanas, vista admin por hash y drawer del asistente.
- `api/client.ts`: cliente HTTP y contratos TypeScript.
- `pages/*.tsx`: paginas de dominio, `AdminPage.tsx` y revision de duplicados.
- `components/*.tsx`: tablas, metricas, graficos, importacion y chat.

### 5.5 Infraestructura

- `docker-compose.yml`: despliegue completo.
- `backend/Dockerfile`: empaqueta API + ETL.
- `frontend/Dockerfile`: compila React y lo sirve con Nginx.
- `infra/nginx/default.conf`: proxy hacia la API y SPA fallback.
- `scripts/*.ps1`: automatizacion de arranque y reinicio de demo.

---

## 6. Modelo de datos

### 6.1 Esquema `stg`

`stg` actua como una capa de aterrizaje.

Caracteristicas:

- las tablas se crean dinamicamente a partir del nombre de la hoja,
- las columnas se normalizan para encajar en PostgreSQL,
- se conservan metadatos de origen:
  - `carga_timestamp`
  - `origen_archivo`
  - `origen_hoja`
  - `load_audit_id`

Tabla clave:

- `stg.load_audit`: auditoria de las cargas, estado, hash y mensaje final.

### 6.2 Esquema `core`

`core` es el esquema normalizado y estable.

Dominios principales:

- `personal_investigacion`
- `publicacion`
- `editorial`
- `proyecto`
- `informe`
- `propiedad_intelectual_software`
- `registro_marca`
- `premio`
- `proyecto_fin_estudios`
- `actividad_divulgacion`
- `actividad_formacion`

Tablas puente:

- `personal_publicacion`
- `personal_proyecto`
- `personal_informe`
- `personal_propiedad`
- `personal_premio`

Tablas de calidad del dato:

- `personal_alias`
- `personal_duplicate_candidate`

### 6.3 Idea conceptual del modelo

```mermaid
erDiagram
    PERSONAL_INVESTIGACION ||--o{ PERSONAL_PUBLICACION : participa
    PUBLICACION ||--o{ PERSONAL_PUBLICACION : tiene

    PERSONAL_INVESTIGACION ||--o{ PERSONAL_PROYECTO : participa
    PROYECTO ||--o{ PERSONAL_PROYECTO : tiene

    PERSONAL_INVESTIGACION ||--o{ PERSONAL_INFORME : participa
    INFORME ||--o{ PERSONAL_INFORME : tiene

    PERSONAL_INVESTIGACION ||--o{ PERSONAL_PROPIEDAD : participa
    PROPIEDAD_INTELECTUAL_SOFTWARE ||--o{ PERSONAL_PROPIEDAD : tiene

    PERSONAL_INVESTIGACION ||--o{ PERSONAL_PREMIO : participa
    PREMIO ||--o{ PERSONAL_PREMIO : tiene
```

---

## 7. Flujos principales

### 7.1 Flujo de importacion ETL

```mermaid
sequenceDiagram
    participant User as Usuario
    participant FE as Frontend
    participant API as FastAPI
    participant ETL as Modulos ETL
    participant DB as PostgreSQL
    participant AI as Asistente

    User->>FE: Sube Excel o envia formulario
    FE->>API: POST /api/uploads/excel o /manual
    API->>ETL: read_excel / build_manual_dataframe
    ETL->>DB: register_load / register_virtual_load
    ETL->>DB: load_staging(...)
    ETL->>ETL: filter_valid_rows(...)
    ETL->>DB: load_core(...)
    ETL->>DB: update_status(...)
    API-->>FE: resumen de carga e incidencias
    API->>AI: reindex en background si esta activado
```

### Resumen operativo

1. el backend recibe el fichero o el payload manual,
2. registra la carga en auditoria,
3. escribe la entrada cruda en `stg`,
4. valida por hoja,
5. descarta filas invalidas para `core`,
6. inserta y relaciona entidades normalizadas,
7. recalcula candidatos a duplicado,
8. opcionalmente relanza el indice del asistente.

### 7.2 Flujo del dashboard

```mermaid
sequenceDiagram
    participant U as Usuario
    participant FE as React
    participant API as FastAPI
    participant DB as PostgreSQL

    U->>FE: Abre una pestana
    FE->>API: GET /api/insights/...
    API->>DB: SELECT agregados y detalle
    DB-->>API: filas
    API-->>FE: JSON resumido
    FE-->>U: metricas + tablas + graficos
```

### 7.3 Flujo del asistente IA

```mermaid
flowchart TD
    Q[Pregunta del usuario] --> M[Selector de modo]
    M -->|sql| SQL[Generacion SQL]
    M -->|rag| RAG[Recuperacion semantica]
    M -->|hybrid| H[SQL + RAG]

    SQL --> V[Validador SQL]
    V --> X[Ejecucion segura sobre core]
    RAG --> I[Consulta al indice Chroma]
    H --> V
    H --> I

    X --> S[Sintesis final LLM]
    I --> S
    S --> R[Respuesta con fuentes]
```

### Regla clave del asistente

El asistente no ejecuta SQL libre:

- genera SQL con el LLM,
- lo valida con `sql_validator.py`,
- restringe tablas al esquema `core`,
- obliga a `SELECT` o `WITH ... SELECT`,
- bloquea instrucciones peligrosas,
- y limita el `LIMIT` maximo.

---

## 8. Estructura del repositorio

```text
app/
├── backend/
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── src/
│   │   ├── app_api/
│   │   │   ├── main.py
│   │   │   ├── db.py
│   │   │   ├── routers/
│   │   │   └── services/assistant/
│   │   └── etl/
│   │       ├── config.py
│   │       ├── extract/
│   │       ├── load_stg/
│   │       ├── transform/
│   │       ├── load_core/
│   │       ├── shared/
│   │       └── import_schema.py
│   └── tests/
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── vite.config.ts
│   └── src/
│       ├── App.tsx
│       ├── main.tsx
│       ├── api/
│       ├── components/
│       ├── pages/
│       └── utils/
├── db/
│   └── init/
├── data/
│   └── ai_index/
├── infra/
│   └── nginx/
├── scripts/
├── docker-compose.yml
└── README.md
```

---

## 9. Backend y ETL

### 9.1 Punto de entrada backend

Archivo: `backend/src/app_api/main.py`

Responsabilidades:

- crear la aplicacion FastAPI,
- configurar CORS para desarrollo local,
- registrar routers,
- crear indices auxiliares al arrancar,
- bootstrap del servicio del asistente.

### 9.2 Routers principales

### `routers/health.py`

- `GET /health`

### `routers/uploads.py`

- recibe Excel o formularios manuales,
- reutiliza el ETL,
- devuelve resumen de filas aceptadas, rechazadas e incidencias.

### `routers/insights.py`

- construye los JSON agregados consumidos por cada pagina del dashboard.
- combina metricas, rankings, series temporales y filas detalle.

### `routers/publications.py`

- listado simple de publicaciones,
- estadisticas por tipo y ano.

### `routers/authors.py`

- listado de posibles duplicados,
- recomputacion de candidatos,
- merge o descarte de duplicados.

### `routers/assistant.py`

- chat,
- reindexado,
- consulta de estado del indice.

### 9.3 Modulo ETL mas importante: `load_core/loader.py`

Es el archivo mas complejo del proyecto y concentra gran parte de la logica de negocio:

- parsing de fechas, numeros y anos,
- normalizacion de nombres,
- canonizacion de personas,
- deteccion de duplicados,
- gestion de aliases,
- busqueda de registros existentes,
- insercion por dominio,
- relacion entre entidades,
- inicializacion del esquema `core` si aun no existe.

### Regla importante de negocio

La carga en `core` intenta ser **idempotente a nivel semantico**:

- antes de insertar, busca si el registro ya existe,
- si existe, evita duplicarlo,
- y en entidades con personal asociado inserta la relacion puente con `ON CONFLICT DO NOTHING`.

---

## 10. Frontend

### 10.1 Estructura de navegacion

El frontend no usa React Router. La pantalla principal se decide con el hash:

- `index.html` -> login simple,
- `index.html#dashboard` -> dashboard principal de consulta,
- `index.html#admin` -> vista administrativa de operaciones.

La autenticacion es deliberadamente minima:

- el login y el registro llaman a `/auth/login` y `/auth/register`,
- el token JWT se guarda en `localStorage`,
- el cliente API adjunta `Authorization: Bearer <token>` en las llamadas al backend,
- y el dashboard y la vista admin quedan protegidos por el estado de sesion del frontend.

La vista admin no comprueba el rol real del usuario. Es una decision de alcance: sirve para mostrar donde vivirian las operaciones administrativas sin implementar un sistema RBAC completo. En un sistema productivo podria evolucionar a cookies httpOnly, SSO corporativo UC3M y gestion de permisos mas completa.

### 10.2 Pestanas principales

- Publicaciones
- Autores
- Proyectos
- Patentes y marcas
- Informes
- Divulgacion y formacion
- Premios
- TFEs

Cada pagina:

- llama a un endpoint de `api/client.ts`,
- recibe un summary ya preparado,
- renderiza metricas,
- renderiza graficos con `recharts`,
- y muestra una tabla de detalle.

El dashboard se mantiene como zona de consulta. Las acciones que modifican o mantienen datos se han movido a la vista admin.

### 10.3 Vista admin

La vista admin (`AdminPage.tsx`) concentra operaciones que no deberian aparecer en la vista de investigadores:

- revision manual de autores duplicados, usando los endpoints de `routers/authors.py`,
- importacion Excel o manual, usando `ImportPanel`, `UploadDropzone` y `ManualUploadForm`,
- reindexado del asistente IA, usando `/api/assistant/reindex`,
- gestion visual de usuarios y roles preparada para una evolucion futura,
- auditoria visual de cargas basada en el ultimo resultado de importacion de la sesion,
- bloque visual de borrados y recuperacion como diseno futuro.

La pantalla muestra solo un panel de acciones. Cada accion abre un modal con su contenido para no sobrecargar la pagina principal.

### 10.4 Componentes clave

- `AdminPage.tsx`: panel de acciones administrativas y modales de operacion.
- `DuplicateReviewPage.tsx`: revision manual y fusion/descarte de candidatos duplicados.
- `AssistantChat.tsx`: drawer del asistente y estado del chat.
- `ImportPanel.tsx`: selector entre formulario manual y Excel, usado desde admin.
- `ManualUploadForm.tsx`: formulario dinamico basado en `fetchManualImportSchema()`.
- `UploadDropzone.tsx`: subida drag and drop.
- `UploadResultDialog.tsx`: resumen de importacion e incidencias.
- `DataTable.tsx`: tabla generica.
- `MetricCards.tsx`: tarjetas KPI.
- `HorizontalBarChart.tsx`: grafico reutilizable para rankings.

---

## 11. API expuesta

### 11.1 Salud

```http
GET /health
```

### 11.2 Autenticacion

```http
POST /auth/register
POST /auth/login
GET /auth/me
```

`/auth/me`, el asistente, las cargas, la revision de duplicados y las mutaciones de datos requieren token JWT. `GET /health`, documentacion y endpoints de consulta del dashboard se mantienen sin proteccion backend para no ampliar innecesariamente el alcance.

### 11.3 Dashboard

```http
GET /api/insights/publications
GET /api/insights/people
GET /api/insights/projects
GET /api/insights/property
GET /api/insights/reports
GET /api/insights/engagement
GET /api/insights/awards
GET /api/insights/theses
```

### 11.4 Publicaciones

```http
GET /api/publications
GET /api/publications/stats/types
GET /api/publications/stats/years
```

### 11.5 Autores y duplicados

```http
GET /api/authors/duplicates
POST /api/authors/duplicates/recompute
POST /api/authors/duplicates/{candidate_id}/merge
POST /api/authors/duplicates/{candidate_id}/reject
POST /api/authors/duplicates/{candidate_id}/keep
POST /api/authors/duplicates/{candidate_id}/discard
```

Estos endpoints se consumen desde la accion administrativa de revision de duplicados.

### 11.6 Uploads

```http
GET /api/uploads/manual/schema
POST /api/uploads/excel
POST /api/uploads/manual
```

Estos endpoints se consumen desde la accion administrativa de importacion.

### 11.7 Asistente

```http
GET /api/assistant/status
POST /api/assistant/reindex
POST /api/assistant/chat
```

El chat se usa desde el dashboard. El estado y reindexado del asistente se muestran como operacion administrativa.

---

## 12. Asistente IA hibrido

### 12.1 Subcomponentes internos

El asistente esta implementado en `backend/src/app_api/services/assistant`.

Modulos principales:

- `mode_selector.py`: decide `sql`, `rag` o `hybrid`.
- `catalog.py`: describe tablas permitidas y tablas relevantes segun la pregunta y la pestana.
- `sql_validator.py`: valida la consulta generada por el LLM.
- `documents.py`: convierte filas y descripciones de esquema en documentos indexables.
- `indexer.py`: extrae documentos desde `core`.
- `vector_store.py`: persiste y consulta el indice Chroma.
- `llm.py`: encapsula llamadas a OpenAI para embeddings, SQL y sintesis final.
- `service.py`: orquesta todo.

### 12.2 Estrategia de respuesta

### Modo SQL

Adecuado para:

- totales,
- rankings,
- comparativas,
- filtros,
- tendencias.

### Modo RAG

Adecuado para:

- resumenes,
- preguntas semanticas,
- descripcion de registros,
- preguntas donde importa el texto libre.

### Modo Hybrid

Adecuado para:

- preguntas mixtas,
- insights,
- comparaciones con explicacion textual.

### 12.3 Persistencia del indice

El indice del asistente se guarda en:

- `data/ai_index`

Esto significa que:

- sobrevive a reinicios si el volumen o carpeta persiste,
- puede reconstruirse via endpoint o tras uploads,
- y depende de que `OPENAI_API_KEY` este configurada.

---

## 13. Configuracion

El archivo central es `backend/src/etl/config.py`.

Variables importantes:

```env
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=etl_db
POSTGRES_PORT=5432
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/etl_db

OPENAI_API_KEY=
OPENAI_CHAT_MODEL=gpt-4.1-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
AI_INDEX_DIR=/app/data/ai_index
AI_AUTO_REINDEX_ON_UPLOAD=true
AI_SQL_TIMEOUT_MS=5000
AI_SQL_DEFAULT_LIMIT=50
AI_SQL_MAX_LIMIT=200
AI_RETRIEVAL_DEFAULT_K=8

AUTH_RESTRICT_DOMAINS=true
AUTH_ALLOWED_DOMAINS=inf.uc3m.es
JWT_SECRET_KEY=change-me-in-local-env-change-me
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=480
```

### Observaciones

- si `DATABASE_URL` no se define, el backend intenta construirla con `POSTGRES_*`,
- si `OPENAI_API_KEY` falta, el asistente no podra chatear ni reindexar,
- `AI_AUTO_REINDEX_ON_UPLOAD=true` hace que cada importacion intente refrescar el indice,
- `AUTH_RESTRICT_DOMAINS=true` limita el registro a los dominios de `AUTH_ALLOWED_DOMAINS`,
- `JWT_SECRET_KEY` debe configurarse en cada entorno; el valor de ejemplo no es un secreto real.

### 13.1 Autenticacion minima

Esta implementacion es pequena a proposito para no desviar el alcance principal del TFG: ETL, visualizacion y asistente Text-to-SQL/RAG.

Modelo de usuario:

- `id`
- `email`
- `full_name`
- `hashed_password`
- `role`
- `is_active`
- `created_at`
- `updated_at`

Roles preparados:

- `admin`
- `investigador`

Los registros nuevos reciben el rol `investigador`. El backend conserva la autenticacion basica y la obtencion del usuario actual, pero no aplica RBAC en esta version.

La vista admin actual es deliberadamente visual y de alcance acotado: se puede abrir por cualquier usuario autenticado y muestra una gestion de usuarios/accesos de ejemplo, pero no implementa CRUD real de usuarios ni enforcement de permisos por rol.

Ejemplo de registro:

```bash
curl -X POST http://localhost:8000/auth/register ^
  -H "Content-Type: application/json" ^
  -d "{\"email\":\"usuario@inf.uc3m.es\",\"password\":\"contrasena-segura\",\"full_name\":\"Nombre Apellido\"}"
```

Ejemplo de login:

```bash
curl -X POST http://localhost:8000/auth/login ^
  -H "Content-Type: application/json" ^
  -d "{\"email\":\"usuario@inf.uc3m.es\",\"password\":\"contrasena-segura\"}"
```

Ejemplo de usuario actual:

```bash
curl http://localhost:8000/auth/me ^
  -H "Authorization: Bearer <token>"
```

Limitaciones conscientes:

- no hay recuperacion de contrasena,
- no hay verificacion por email,
- no hay OAuth ni SSO UC3M real,
- no hay refresh tokens complejos,
- no hay gestion avanzada de permisos.

---

## 14. Despliegue local sin Docker

### 14.1 Requisitos

- Python 3.11 o superior
- Node.js 22 o equivalente compatible
- PostgreSQL disponible

### 14.2 Backend

```bash
pip install -e backend[dev]
python scripts/run_api.py
```

La API queda en:

- `http://127.0.0.1:8000`

### 14.3 Frontend

```bash
cd frontend
npm install
npm run dev
```

El frontend queda en:

- `http://127.0.0.1:5173`

En desarrollo, Vite proxya:

- `/auth` -> `http://127.0.0.1:8000`
- `/api` -> `http://127.0.0.1:8000`
- `/health` -> `http://127.0.0.1:8000`

### 14.4 Ejecutar ETL local

```bash
python scripts/etl_run.py --file data/raw/tu_archivo.xlsx
```

Para cargar solo en staging:

```bash
python scripts/etl_run.py --file data/raw/tu_archivo.xlsx --skip-core
```

---

## 15. Despliegue con Docker

### 15.1 Servicios

`docker-compose.yml` define tres servicios:

1. `db`
   - PostgreSQL 16
   - inicializa `db/init`

2. `api`
   - imagen Python
   - instala el backend como paquete editable
   - expone FastAPI en `8000`

3. `frontend`
   - compila React en una etapa Node
   - sirve el build con Nginx
   - proxya `/auth`, `/api` y `/health` al servicio `api`

### 15.2 Arranque rapido

```powershell
.\scripts\docker_up.ps1
```

Este script:

- intenta usar imagenes base desde `docker.io`,
- si falla por conectividad con el registry, reintenta con `mirror.gcr.io`,
- y ejecuta `docker compose up --build -d` salvo que se indique lo contrario.

### Variante sin build

```powershell
.\scripts\docker_up.ps1 -NoBuild
```

### Alternativa directa con Compose

```bash
docker compose up --build -d
```

### 15.3 URLs

- Frontend: `http://localhost:8080`
- API: `http://localhost:8000`
- Health: `http://localhost:8000/health`
- PostgreSQL: `localhost:5432`

### 15.4 Parada

```bash
docker compose down
```

Para borrar tambien los volumenes:

```bash
docker compose down -v
```

### 15.5 Cargar datos dentro del despliegue

```bash
docker compose exec api python /app/scripts/etl_run.py --file /app/data/raw/data.xlsx
```

Para solo staging:

```bash
docker compose exec api python /app/scripts/etl_run.py --file /app/data/raw/data.xlsx --skip-core
```

### 15.6 Reinicio limpio de demo

```powershell
.\scripts\reset_demo.ps1
```

Ese script:

1. hace `docker compose down -v`,
2. reconstruye o reutiliza imagenes,
3. espera a que `/health` responda,
4. carga el Excel de ejemplo por defecto.

Opciones utiles:

```powershell
.\scripts\reset_demo.ps1 -LoadSample:$false
.\scripts\reset_demo.ps1 -SampleFile "/app/data/raw/otro_fichero.xlsx"
.\scripts\reset_demo.ps1 -ForceBuild
```

---

## 16. Operaciones utiles

### 16.1 Logs

```bash
docker compose logs -f api
docker compose logs -f frontend
docker compose logs -f db
```

### 16.2 Estado de contenedores

```bash
docker compose ps
```

### 16.3 Reindexar asistente

```bash
curl -X POST http://localhost:8000/api/assistant/reindex
```

### 16.4 Flujo recomendado para demo

1. ejecutar `.\scripts\reset_demo.ps1`,
2. abrir `http://localhost:8080`,
3. comprobar `http://localhost:8000/health`,
4. revisar varias pestanas del dashboard,
5. entrar en `Ver vista admin`,
6. probar una importacion desde el modal de importacion,
7. revisar duplicados desde el modal de calidad del dato,
8. reindexar el asistente desde el modal de asistente IA si hay `OPENAI_API_KEY`,
9. volver al dashboard y lanzar preguntas SQL, RAG e hibridas.

---

## 17. Verificacion de base de datos

### 17.1 Conexion desde host

```bash
psql -h localhost -p 5432 -U postgres -d etl_db
```

O con tus credenciales reales si difieren de las de ejemplo.

### 17.2 Conexion dentro del contenedor

```bash
docker exec -it uc3m-research-db psql -U postgres -d etl_db
```

### 17.3 Consultas utiles

### Esquemas

```sql
\dn
```

### Tablas staging

```sql
\dt stg.*
```

### Tablas core

```sql
\dt core.*
```

### Auditoria de cargas

```sql
SELECT * FROM stg.load_audit ORDER BY loaded_at DESC LIMIT 20;
```

### Conteos basicos

```sql
SELECT COUNT(*) FROM core.publicacion;
SELECT COUNT(*) FROM core.personal_investigacion;
SELECT COUNT(*) FROM core.proyecto;
```

### Candidatos a duplicado

```sql
SELECT id, nombre_a, nombre_b, score, status
FROM core.personal_duplicate_candidate
ORDER BY score DESC, id ASC
LIMIT 20;
```

---

## 18. Testing

### Ejecutar backend

```bash
.\.venv\Scripts\python.exe -m pytest backend\tests
```

### Ejecutar frontend

```bash
cd frontend
npm test
npm run build
```

El plan de pruebas completo esta documentado en `docs/plan_pruebas.md`.

### Tests especialmente utiles para entender el proyecto

- `test_loader_people_normalization.py`
  - explica la logica de nombres, separadores y canonizacion.

- `test_loader_field_mapping.py`
  - explica como se mapean columnas opcionales y compatibilidad legacy.

- `test_uploads_manual.py`
  - explica el flujo de importacion manual.

- `test_assistant_sql_validator.py`
  - explica las restricciones de seguridad del asistente.

- `test_assistant_mode_selector.py`
  - explica como el asistente decide el modo.

---

## 19. Decisiones y limites actuales

### Decisiones conscientes

- Autenticacion minima con JWT: suficiente para registro, login, sesion frontend y proteccion basica.
- Sin ORM: el acceso a datos se hace con SQL directo sobre `psycopg`.
- ETL y API comparten logica: se prioriza coherencia sobre separacion fisica de servicios.
- Dashboard con endpoints agregados: se evita cargar logica de negocio en el frontend.
- Separacion de vistas: el dashboard queda orientado a consulta y la vista admin concentra operaciones de mantenimiento.
- Vista admin sin RBAC real: se modela la experiencia futura sin convertir la autenticacion en el foco del proyecto.

### Limites actuales

- no hay recuperacion de contrasena, verificacion por email, OAuth, SSO UC3M ni refresh tokens complejos,
- no hay gestion avanzada de roles; existe una vista admin visual, pero no enforcement real de permisos ni administracion persistente de usuarios,
- no hay migraciones versionadas del esquema; el sistema se apoya en SQL de inicializacion y ajustes defensivos en runtime,
- el asistente depende de OpenAI para embeddings, SQL y sintesis,
- el frontend usa navegacion simple por hash y no un router completo.

### Que archivo leer primero para entender la logica

Si vas a estudiar el codigo en profundidad, el orden mas util es:

1. `db/init/01_core.sql`
2. `backend/src/etl/load_core/loader.py`
3. `backend/src/etl/transform/validators.py`
4. `backend/src/app_api/routers/uploads.py`
5. `backend/src/app_api/routers/insights.py`
6. `backend/src/app_api/services/assistant/service.py`
7. `frontend/src/App.tsx`
8. `frontend/src/pages/AdminPage.tsx`
9. `frontend/src/api/client.ts`

---

## Anexo: ejemplos de preguntas para el asistente

### SQL

- `Que autor tiene mas publicaciones?`
- `Cuantos proyectos activos hay hoy?`
- `Top 10 financiadores por numero de proyectos`

### RAG

- `Resume la actividad de divulgacion mas reciente`
- `Habla de las publicaciones relacionadas con accesibilidad`

### Hybrid

- `Que insights relevantes observas entre publicaciones, proyectos y premios?`
