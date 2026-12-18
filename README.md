# Dayflow AI

Asistente inteligente para organizar tareas y objetivos personales, con un chat de IA que ayuda a planificar el día.

## Estado del proyecto
🚧 En desarrollo activo — backend con auth, tareas, eventos, objetivos (goals), estadísticas agregadas y chat con IA (RAG básico sobre las tareas/eventos/objetivos reales del usuario, y function calling para crear/editar/listar/borrar todo ello desde el propio chat) funcionando; frontend con login/registro, lista de tareas (con agrupación opcional bajo un objetivo), calendario, una página de objetivos, una página de estadísticas y chat, todo conectado al backend, con estilos de Tailwind y estados de carga/error consistentes (ver [Roadmap](#roadmap)).

## Stack
- **Frontend:** React 19 + TypeScript, Vite, `react-router-dom`, `axios`, Tailwind CSS v4
- **Backend:** Python 3.12 + FastAPI
- **Base de datos:** PostgreSQL (una instancia para desarrollo y otra, aparte, para tests)
- **Auth:** JWT (access + refresh) con PyJWT, contraseñas con passlib/bcrypt
- **Validación:** Pydantic v2
- **Migraciones:** Alembic
- **Tests:** pytest + `TestClient` de FastAPI
- **IA:** Groq para el chat, con RAG básico (tareas/eventos/objetivos reales del usuario como contexto) y function calling sobre tareas, eventos y objetivos (`create_task`/`update_task`/`list_tasks`/`delete_task`, `create_event`/`update_event`/`list_events`/`delete_event`, `create_goal`/`update_goal`/`list_goals`/`delete_goal`, ejecutadas de verdad contra la base de datos)
- **Infraestructura:** Docker, GitHub Actions (planeado)

Más detalle del modelo de datos y los endpoints en [backend/README.md](backend/README.md).

## Instalación (backend)

Requiere Python 3.12, Docker y Docker Compose.

```bash
# 1. Levanta las dos bases de datos de Postgres (desarrollo y tests)
docker-compose up -d

# 2. Entorno virtual e instalación de dependencias
cd backend
python -m venv venv
venv\Scripts\activate          # en Windows; en Linux/Mac: source venv/bin/activate
pip install -r requirements.txt

# 3. Variables de entorno
cp .env.example .env
# Edita .env y genera un SECRET_KEY propio:
python -c "import secrets; print(secrets.token_hex(32))"
# Y añade tu GROQ_API_KEY (https://console.groq.com/keys) -- solo hace falta
# para el chat (POST /conversations/{id}/chat), el resto de la API funciona sin ella.
# Si el frontend corre en otra URL que no sea localhost:5173, ajusta CORS_ORIGINS.

# 4. Aplica las migraciones a la base de desarrollo
alembic upgrade head

# 5. Arranca la API
uvicorn main:app --reload
```

La API queda en `http://localhost:8000`, con documentación interactiva en `http://localhost:8000/docs`.

### Tests

```bash
cd backend
pytest
```

Los tests corren contra su propia base de datos (el servicio `db_test` de `docker-compose.yml`, ya levantado en el paso 1), nunca contra la de desarrollo. Las migraciones de esa base de test se aplican automáticamente al arrancar la suite — no hace falta ningún paso manual aparte de tener `db_test` arriba.

## Instalación (frontend)

Con el backend ya arriba (paso anterior):

```bash
cd frontend
npm install
cp .env.example .env   # por defecto ya apunta a http://127.0.0.1:8000
npm run dev
```

La app queda en `http://localhost:5173` (o el puerto que Vite elija si ese está ocupado — lo imprime al arrancar; si cambia, añádelo a `CORS_ORIGINS` en el `.env` del backend).

## Roadmap
- [x] Backend base: CRUD de `Task`, `Event` y `Goal` (objetivos, para agrupar tareas; `Task.goal_id` opcional), autenticación JWT (registro/login/refresh), endpoints protegidos y filtrados por usuario
- [x] Frontend: setup del proyecto, capa de API con refresh automático, autenticación (login/registro/sesión persistida), lista de tareas (crear, editar, borrar, filtrar por status/priority, agrupar bajo un objetivo opcional), calendario (eventos agrupados por fecha; crear/editar/borrar), objetivos (crear/editar/borrar, `GoalsPage`), estadísticas (`StatsPage`: tarjetas de totales + barras segmentadas por status/priority de tareas), chat (sidebar de conversaciones + mensajes, conectado a `POST /conversations/{id}/chat`), y un pulido general (Tailwind CSS, spinners y mensajes de error consistentes en toda la app) — falta tests de frontend
- [x] Chat con IA para planificación diaria — `Conversation`/`ChatMessage`, `POST /conversations/{id}/chat` (Groq, con historial, RAG básico sobre las tareas/eventos/objetivos reales del usuario, y function calling para crear/editar/listar/borrar tareas, eventos y objetivos) y su interfaz ya funcionan; falta RAG/function calling más avanzados (embeddings, más herramientas)
- [x] Estadísticas: `GET /stats` (tareas por status/priority/vencidas, eventos próximos/en los próximos 7 días, objetivos vencidos/con tareas agrupadas), con interfaz propia en el frontend (`StatsPage`)
- [x] Tests (pytest, base de datos de test dedicada) — falta CI/CD y tests de frontend
- [ ] Despliegue
