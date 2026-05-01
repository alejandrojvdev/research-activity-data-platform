# Plan de pruebas del sistema

Fecha de revision: 2026-05-01.

## Objetivo

Este plan busca demostrar que los componentes principales de la plataforma han sido probados con una estrategia razonable para un TFG: suficientemente amplia para cubrir la logica critica, pero sin convertir el proyecto en una suite de certificacion completa.

El sistema combina ETL, API FastAPI, frontend React y un asistente IA hibrido. Por eso no conviene usar un unico tipo de prueba. La estrategia se organiza en niveles:

- pruebas unitarias para reglas puras y deterministas,
- pruebas de integracion ligera para endpoints y contratos API,
- pruebas de contrato frontend-backend para payloads esperados,
- pruebas de regresion para reglas de negocio sensibles,
- pruebas manuales o smoke para flujos completos con Docker y base de datos real.

Como referencia tecnica se han revisado las guias oficiales de pytest, FastAPI y Vitest:

- https://docs.pytest.org/en/stable/explanation/anatomy.html
- https://fastapi.tiangolo.com/tutorial/testing/
- https://vitest.dev/guide/

## Componentes criticos

### 1. ETL e importacion de datos

Riesgo principal: insertar datos incorrectos en `core` o perder informacion al mapear hojas Excel/formularios.

Pruebas recomendadas:

- Unitarias de validadores: campos obligatorios, rangos, fechas, duplicados y valores numericos.
- Unitarias de esquema manual: opciones aceptadas, rechazo de campos desconocidos y formularios vacios.
- Regresion de normalizacion: separadores de autores, alias, nombres incompletos y deduplicacion.
- Integracion con BD real, opcional: cargar un Excel minimo y comprobar tablas `stg` + `core`.

Cobertura actual relevante:

- `backend/tests/test_validators.py`
- `backend/tests/test_import_schema.py`
- `backend/tests/test_uploads_manual.py`
- `backend/tests/test_loader_field_mapping.py`
- `backend/tests/test_loader_people_normalization.py`

### 2. API FastAPI y dashboard

Riesgo principal: que el frontend reciba agregados incorrectos o que los endpoints no traduzcan bien errores de dominio a HTTP.

Pruebas recomendadas:

- Integracion ligera con `TestClient`, sustituyendo la conexion a BD por dobles controlados.
- Unitarias de agregados derivados en Python, especialmente donde se calculan metricas a partir de filas SQL.
- Contratos de serializacion: comprobar nombres de campos, `null`, listas y codigos HTTP.
- Smoke con Docker: consultar `/health` y un endpoint `/api/insights/*` sobre una BD inicializada.

Cobertura actual relevante:

- `backend/tests/test_publications_api.py`
- `backend/tests/test_insights_dashboard.py`
- `backend/tests/test_uploads_manual.py`
- `backend/tests/test_assistant_router.py`

### 3. Asistente IA

Riesgo principal: generar SQL inseguro, consultar tablas no permitidas o responder con modo incorrecto.

Pruebas recomendadas:

- Unitarias del selector de modo: `sql`, `rag`, `hybrid`.
- Unitarias del validador SQL: solo `SELECT`, tablas permitidas, limites, CTEs y rechazo de operaciones peligrosas.
- Unitarias de catalogo/documentos: documentos indexables y tablas relevantes por pestana.
- Integracion con LLM mockeado: no depender de OpenAI en CI.
- Prueba manual con API key real: una pregunta SQL, una RAG y una hibrida.

Cobertura actual relevante:

- `backend/tests/test_assistant_mode_selector.py`
- `backend/tests/test_assistant_sql_validator.py`
- `backend/tests/test_assistant_catalog.py`
- `backend/tests/test_assistant_documents.py`
- `backend/tests/test_assistant_router.py`

### 4. Frontend React

Riesgo principal: que la UI formatee mal datos, envie payloads incorrectos o no refleje el contrato de la API.

Pruebas recomendadas:

- Unitarias de utilidades puras: numeros, porcentajes, fechas y etiquetas temporales.
- Unitarias del cliente HTTP: rutas, metodos, cabeceras, cuerpo JSON y manejo de errores.
- E2E ligero futuro con Playwright: carga inicial, cambio de pestanas, importacion manual mockeada y apertura del asistente.
- Pruebas visuales manuales: revisar dashboard en desktop y movil tras cambios de layout.

Cobertura actual relevante:

- `frontend/src/utils/dashboardMetrics.test.ts`
- `frontend/src/api/client.test.ts`

## Casos implementados en esta iteracion

### Backend

- Se corrigieron dos tests de importacion manual que usaban valores antiguos no permitidos por el esquema actual.
- Se anadio `test_insights_dashboard.py` para cubrir:
  - deteccion de columnas actuales de divulgacion,
  - compatibilidad con esquema legacy,
  - calculo de metricas de personas y mezcla de dominios.
- Se anadio `test_publications_api.py` para cubrir:
  - serializacion del listado de publicaciones mediante `TestClient`,
  - `DELETE /api/publications/{id}` con respuesta `204`,
  - `DELETE` sobre id inexistente con respuesta `404`.

### Frontend

- Se anadio Vitest como dependencia de desarrollo.
- Se anadio script `npm test`.
- Se anadio `dashboardMetrics.test.ts` para cubrir:
  - normalizacion de numeros,
  - porcentajes con total cero,
  - formato decimal,
  - etiquetas de rango temporal.
- Se anadio `client.test.ts` para cubrir:
  - lectura de resumen de publicaciones,
  - envio del chat del asistente,
  - envio de importacion manual,
  - propagacion de errores HTTP.

## Comandos de verificacion

Desde la raiz del repositorio:

```powershell
.\.venv\Scripts\python.exe -m pytest backend\tests
```

Resultado comprobado: `44 passed`.

Desde `frontend`:

```powershell
npm test
npm run build
```

Resultado comprobado:

- `npm test`: 2 ficheros, 8 tests, todos correctos.
- `npm run build`: build de produccion correcto. Vite avisa de un chunk mayor de 500 kB, sin bloquear la compilacion.

## Riesgos y huecos conscientes

- No hay una prueba automatica con PostgreSQL real que ejecute un flujo Excel completo. Es recomendable para una fase posterior, usando Docker Compose y un dataset minimo.
- No hay pruebas E2E de navegador. Para este alcance, las utilidades y el cliente HTTP dan buena cobertura de logica frontend, pero no validan interaccion visual completa.
- No se invoca OpenAI en tests automaticos. Es una decision correcta para mantener pruebas reproducibles; las pruebas con API key real deben ser smoke/manuales.
- `npm audit` reporta vulnerabilidades en dependencias (`lodash` en produccion y tambien `vite`, `postcss`, `picomatch` en desarrollo). Esto queda fuera del plan de pruebas, pero deberia tratarse como tarea de mantenimiento de dependencias.

## Lineas futuras

Como trabajo futuro, la suite podria ampliarse en varias direcciones si el proyecto evolucionase hacia un entorno de produccion o mantenimiento continuado:

1. Crear fixture Docker de BD de test con datos minimos de publicaciones, autores, proyectos y divulgacion.
2. Anadir una prueba de integracion real para `GET /api/insights/publications`.
3. Anadir una prueba de upload Excel con un fichero pequeno de ejemplo y comprobar auditoria + inserciones.
4. Anadir un smoke E2E con Playwright para dashboard, importacion manual mockeada y asistente mockeado.
5. Incorporar estos comandos a CI: backend pytest, frontend vitest, frontend build.

Estas lineas no se consideran necesarias para validar el alcance actual del TFG; sirven para explicar como podria reforzarse la estrategia de pruebas si el sistema siguiera creciendo.
