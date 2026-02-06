# Plataforma de Gestión y Análisis de Datos Científicos

## 🎯 Objetivo del Proyecto
Este proyecto forma parte del Trabajo Fin de Grado en Ingeniería Informática.  
Su objetivo es **diseñar, implementar y desplegar una plataforma web inteligente** para la **gestión, almacenamiento, visualización y análisis de datos científicos estructurados** generados por grupos de investigación.

En una primera fase, el proyecto se centra en el **desarrollo de un sistema ETL (Extract, Transform, Load)** que permita:
- Importar datos desde hojas de cálculo (Excel).
- Almacenarlos en un **esquema de staging (stg)** en PostgreSQL.
- Transformarlos y normalizarlos hacia un **modelo relacional (core)** basado en un diagrama E/R definido previamente.
- Garantizar la calidad, trazabilidad y consistencia de los datos.

---

## Puesta en marcha local
- El fichero de orquestación de servicios vive ahora en `infra/docker-compose.yml`.
- Ejecuta los contenedores desde la raíz del repositorio con:

```bash
docker compose -f infra/docker-compose.yml up -d
```

## Backend / ETL
- Código en `backend/src/etl` organizado en etapas: `extract` (lectura Excel), `load_stg` (carga cruda en esquema `stg`), `transform` (validaciones/normalización), `load_core` (inserción en esquema `core`).
- Dependencias declaradas en `backend/pyproject.toml`. Instala en local con `pip install -e backend[dev]`.
- Ejecución rápida de la carga: `python scripts/etl_run.py --file data/samples/demo.xlsx --skip-core` (requiere Postgres activo y variables en `.env`).

