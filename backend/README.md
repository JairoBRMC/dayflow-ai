Instrucciones de instalación y arranque en el [README de la raíz](../README.md). Esta página documenta el modelo de datos y los endpoints.

## Modelo de datos

### User
| Campo | Tipo | Descripción |
|---|---|---|
| id | UUID | Identificador único |
| email | string | Email del usuario, único |
| hashed_password | string | Contraseña cifrada (bcrypt vía passlib) |
| created_at | datetime | Fecha de registro |

### Task
| Campo | Tipo | Descripción |
|---|---|---|
| id | UUID | Identificador único |
| title | string | Título de la tarea |
| description | string (opcional) | Detalle adicional |
| status | enum | pending / in_progress / done |
| priority | enum | low / medium / high |
| due_date | date (opcional) | Fecha límite |
| user_id | FK → User | Propietario de la tarea |
| goal_id | FK → Goal (opcional) | Objetivo al que agrupa esta tarea, si tiene uno |
| created_at | datetime | Fecha de creación |

### Goal
| Campo | Tipo | Descripción |
|---|---|---|
| id | UUID | Identificador único |
| title | string | Título del objetivo |
| description | string (opcional) | Detalle adicional |
| target_date | date (opcional) | Fecha objetivo |
| user_id | FK → User | Propietario del objetivo |
| created_at | datetime | Fecha de creación |

### Event
| Campo | Tipo | Descripción |
|---|---|---|
| id | UUID | Identificador único |
| title | string | Título del evento |
| description | string (opcional) | Detalle adicional |
| start_time | datetime | Inicio |
| end_time | datetime | Fin (debe ser posterior a `start_time`) |
| user_id | FK → User | Propietario del evento |
| created_at | datetime | Fecha de creación |

### Conversation
| Campo | Tipo | Descripción |
|---|---|---|
| id | UUID | Identificador único |
| title | string (opcional) | Título de la conversación |
| user_id | FK → User | Propietario de la conversación |
| created_at | datetime | Fecha de creación |

### ChatMessage
| Campo | Tipo | Descripción |
|---|---|---|
| id | UUID | Identificador único |
| conversation_id | FK → Conversation | Conversación a la que pertenece |
| role | enum | user / assistant |
| content | text | Contenido del mensaje |
| created_at | datetime | Fecha del mensaje |

> `ChatMessage` no tiene `user_id` propio: el dueño se hereda a través de `conversation_id → Conversation.user_id`, porque un mensaje solo tiene sentido dentro de la conversación de un usuario concreto. La única forma de crear un `ChatMessage` es a través de `POST /conversations/{id}/chat` (ver más abajo).

### Relaciones
- Un **User** tiene muchas **Task** (1:N)
- Un **User** tiene muchos **Event** (1:N)
- Un **User** tiene muchos **Goal** (1:N)
- Un **Goal** tiene muchas **Task** (1:N, opcional: una Task puede no tener Goal)
- Un **User** tiene muchas **Conversation** (1:N)
- Una **Conversation** tiene muchos **ChatMessage** (1:N)

> `Task.user_id`/`Event.user_id` son `nullable=True` a nivel de base de datos por una razón histórica: cuando se añadió la FK ya existían filas de antes de tener auth. En vez de borrarlas se dejaron huérfanas (invisibles vía la API, nunca aparecen en los filtros por usuario). Todo lo creado a través de la API siempre lleva `user_id`.
>
> `Task.goal_id` es opcional de verdad, no solo a nivel de base de datos: agrupar tareas bajo un objetivo es útil pero nunca obligatorio. Si se borra el `Goal`, sus tareas no se borran (`ondelete="SET NULL"`) -- solo quedan sin agrupar.

![Diagrama ER](./Docs/er-diagram.png)

## Endpoints

Todos los endpoints bajo `/tasks`, `/events`, `/goals` y `/conversations` requieren autenticación (`Authorization: Bearer <access_token>`) y solo devuelven/afectan datos del usuario autenticado — intentar acceder a un recurso de otro usuario da `404`, igual que si no existiera.

El backend tiene CORS habilitado (`CORS_ORIGINS` en `.env`, por defecto cubre `localhost:5173`/`127.0.0.1:5173`) para que el frontend en Vite pueda llamarlo directamente desde el navegador.

### Auth
| Método y ruta | Descripción |
|---|---|
| `POST /auth/register` | Crea un usuario. Body JSON `{email, password}`. `400` si el email ya existe. |
| `POST /auth/login` | Credenciales como form-data (`username` = email, `password`). Devuelve `{access_token, refresh_token, token_type}`. `401` si son incorrectas. |
| `POST /auth/refresh` | Body JSON `{refresh_token}`. Devuelve un par de tokens nuevo. `401` si el refresh token no es válido, expiró, o es en realidad un access token. |
| `GET /auth/me` | Devuelve el `UserOut` del usuario autenticado. Pensado para que el frontend sepa quién está logueado al cargar la página (con solo el `access_token` guardado, sin repetir credenciales). |

El access token dura 30 minutos; el refresh, 7 días. No hay revocación de tokens (logout) todavía.

### Task
| Método y ruta | Descripción |
|---|---|
| `POST /tasks` | Crea una tarea. `goal_id` opcional en el body; si se indica, `404` si no es un goal tuyo. |
| `GET /tasks` | Lista las tareas del usuario. Filtros opcionales `?status=` y `?priority=`. |
| `GET /tasks/{id}` | Una tarea concreta. `404` si no existe o no es tuya. |
| `PUT /tasks/{id}` | Actualización parcial: solo se cambian los campos enviados (incluido `goal_id`, para agrupar/desagrupar la tarea de un goal). |
| `DELETE /tasks/{id}` | Borra la tarea. `204` si se borró, `404` si no existía. |

### Goal
| Método y ruta | Descripción |
|---|---|
| `POST /goals` | Crea un objetivo. |
| `GET /goals` | Lista los objetivos del usuario, más reciente primero. |
| `GET /goals/{id}` | Un objetivo concreto. `404` si no existe o no es tuyo. |
| `PUT /goals/{id}` | Actualización parcial: solo se cambian los campos enviados. |
| `DELETE /goals/{id}` | Borra el objetivo. `204` si se borró, `404` si no existía. Sus tareas asociadas no se borran, quedan con `goal_id: null`. |

### Event
| Método y ruta | Descripción |
|---|---|
| `POST /events` | Crea un evento. `422` si `end_time` no es posterior a `start_time`. |
| `GET /events` | Lista los eventos del usuario, ordenados por `start_time`. |
| `GET /events/{id}` | Un evento concreto. `404` si no existe o no es tuyo. |
| `PUT /events/{id}` | Actualización parcial; si el resultado deja `end_time <= start_time`, `422`. |
| `DELETE /events/{id}` | Borra el evento. `204` si se borró, `404` si no existía. |

### Conversation
| Método y ruta | Descripción |
|---|---|
| `POST /conversations` | Crea una conversación vacía. Body JSON `{title}` opcional. |
| `GET /conversations` | Lista las conversaciones del usuario, más reciente primero. |
| `GET /conversations/{id}` | La conversación con todos sus mensajes (`messages: []` si no tiene ninguno). `404` si no existe o no es tuya. |
| `DELETE /conversations/{id}` | Borra la conversación y sus mensajes (cascada). `204` si se borró, `404` si no existía. |
| `POST /conversations/{id}/chat` | Body JSON `{message}`. Guarda el mensaje, llama a Groq con el historial de la conversación **más un mensaje de sistema con las tareas pendientes/en progreso, los eventos próximos y los objetivos (goals) reales del usuario** (RAG básico, ver `rag.py`), **y la posibilidad de pedir `create_task`/`update_task`/`list_tasks`/`delete_task`/`create_event`/`update_event`/`list_events`/`delete_event`/`create_goal`/`update_goal`/`list_goals`/`delete_goal`** (function calling, ver `function_calling.py`) — si las pide, se ejecutan de verdad contra la base de datos y se le vuelve a preguntar con el resultado hasta que responda en lenguaje natural. Guarda y devuelve esa respuesta final. `502` si Groq falla (el mensaje del usuario queda guardado igualmente). |

El chat necesita `GROQ_API_KEY` en `.env` (ver `.env.example`); el resto de la API funciona sin ella. El contexto de RAG excluye tareas `done` y eventos ya pasados (no aportan a planificar), y solo mira las filas del propio usuario — las doce funciones de function calling también están limitadas al usuario autenticado (igual que cualquier otro endpoint): no se puede editar, leer ni borrar la tarea/evento/objetivo de otro usuario desde el chat. El function calling ya cubre `Task`, `Event` y `Goal` (crear, editar, listar, borrar en los tres casos), incluyendo poder agrupar una tarea bajo un objetivo (`goal_id` en `create_task`/`update_task`).

### Stats
| Método y ruta | Descripción |
|---|---|
| `GET /stats` | Estadísticas agregadas del usuario autenticado: tareas (total, por `status`, por `priority`, vencidas — `due_date` pasada y `status != done`), eventos (total, próximos — `end_time` futuro —, y los que caen en los próximos 7 días), y objetivos (total, vencidos — `target_date` pasada —, y cuántos tienen al menos una tarea agrupada). Solo lectura, sin filtros ni paginación; ver `stats_tools.py`. |

Para probar la API de forma interactiva: `http://localhost:8000/docs` (el botón "Authorize" acepta las credenciales de `/auth/login` directamente).

## Tests

```bash
pytest
```

No hace falta `GROQ_API_KEY` para correr los tests: `tests/test_chat.py` sustituye la llamada real a Groq por un doble determinista (ver el fixture `fake_groq`, que también puede simular que Groq pide una function call antes de responder), así que la suite no gasta cuota ni depende de la red. La conectividad real con Groq (y que de verdad decida llamar a las funciones cuando tiene sentido) se comprueba a mano, no en pytest.

Los tests usan una base de datos de Postgres aparte (`db_test` en el [docker-compose.yml](../docker-compose.yml) de la raíz, puerto `5434`), nunca la de desarrollo. `tests/conftest.py` lee `TEST_DATABASE_URL` del `.env` y le aplica las migraciones de Alembic automáticamente antes del primer test, así que solo hace falta tener el contenedor `db_test` levantado (`docker-compose up -d` desde la raíz ya lo incluye).

Cada test que necesita un usuario/tarea/evento lo crea vía la propia API y lo borra en el teardown de su fixture (ver `tests/conftest.py`) — no hay rollback de transacción por test. El coste real de la suite es el hashing de contraseñas con bcrypt, no las queries a la base de datos, así que no compensa la complejidad de un esquema transaccional por ahora.
