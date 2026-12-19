import { useEffect, useState } from "react";
import { ErrorBanner } from "../components/ErrorBanner";
import { Spinner } from "../components/Spinner";
import { TaskForm } from "../components/TaskForm";
import { TaskItem } from "../components/TaskItem";
import { listGoals, type Goal } from "../api/goals";
import {
    createTask,
    deleteTask,
    listTasks,
    PRIORITY_LABELS,
    STATUS_LABELS,
    updateTask,
    type Task,
    type TaskCreateInput,
    type TaskPriority,
    type TaskUpdateInput,
} from "../api/tasks";
import { secondaryButtonClass, selectClass } from "../lib/ui";

// "done" no es un filtro más en el desplegable de estado -- las tareas hechas
// viven en su propia vista (viewMode "completed"), para que la lista de tareas
// activas no se llene de tareas ya terminadas.
type ActiveStatusFilter = "all" | "pending" | "in_progress";
type PriorityFilter = TaskPriority | "all";
type ViewMode = "active" | "completed";
type SortOption = "due_asc" | "due_desc" | "priority_desc" | "priority_asc";

const SORT_LABELS: Record<SortOption, string> = {
    due_asc: "Fecha límite (más próxima primero)",
    due_desc: "Fecha límite (más lejana primero)",
    priority_desc: "Prioridad (alta a baja)",
    priority_asc: "Prioridad (baja a alta)",
};

const PRIORITY_RANK: Record<TaskPriority, number> = { low: 1, medium: 2, high: 3 };

// Derivado en cada render a partir de `tasks`, igual que CalendarPage deriva su
// agrupación por fecha -- no hace falta guardar el orden en su propio estado.
function sortTasks(tasks: Task[], sortOption: SortOption): Task[] {
    const sorted = [...tasks];
    sorted.sort((a, b) => {
        switch (sortOption) {
            case "due_asc":
            case "due_desc": {
                // Sin fecha límite siempre al final, sea cual sea la dirección --
                // no es ni "la más próxima" ni "la más lejana", así que no debería
                // saltar a un extremo u otro según el orden elegido.
                if (a.due_date === b.due_date) return 0;
                if (a.due_date === null) return 1;
                if (b.due_date === null) return -1;
                const diff = a.due_date.localeCompare(b.due_date);
                return sortOption === "due_asc" ? diff : -diff;
            }
            case "priority_desc":
                return PRIORITY_RANK[b.priority] - PRIORITY_RANK[a.priority];
            case "priority_asc":
                return PRIORITY_RANK[a.priority] - PRIORITY_RANK[b.priority];
        }
    });
    return sorted;
}

export function TasksPage() {
    const [tasks, setTasks] = useState<Task[]>([]);
    const [goals, setGoals] = useState<Goal[]>([]);
    const [viewMode, setViewMode] = useState<ViewMode>("active");
    const [statusFilter, setStatusFilter] = useState<ActiveStatusFilter>("all");
    const [priorityFilter, setPriorityFilter] = useState<PriorityFilter>("all");
    const [sortOption, setSortOption] = useState<SortOption>("due_asc");
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        // Lista de objetivos para el selector de TaskForm/TaskItem -- independiente
        // de los filtros de status/priority, así que va en su propio efecto, sin
        // bloquear el estado de carga de la lista de tareas (datos solo para el
        // selector, un fallo aquí no debería impedir ver las tareas).
        let cancelled = false;
        listGoals()
            .then((data) => {
                if (!cancelled) {
                    setGoals(data);
                }
            })
            .catch(() => {
                // silencioso: sin objetivos disponibles, el selector queda vacío
            });
        return () => {
            cancelled = true;
        };
    }, []);

    useEffect(() => {
        let cancelled = false;

        // Nada de setState síncrono aquí (eslint-plugin-react-hooks: set-state-in-effect):
        // "empezar a cargar" también se marca dentro de una promesa, no en el cuerpo del efecto.
        Promise.resolve().then(() => {
            if (!cancelled) {
                setIsLoading(true);
                setError(null);
            }
        });

        // El backend solo filtra por un valor exacto de status, no por "distinto de
        // done" -- en la vista "completed" se pide done directamente; en "active" se
        // pide el filtro elegido (o nada, que trae los tres estados) y las done se
        // descartan después client-side.
        listTasks({
            status: viewMode === "completed" ? "done" : statusFilter === "all" ? undefined : statusFilter,
            priority: priorityFilter === "all" ? undefined : priorityFilter,
        })
            .then((data) => {
                if (!cancelled) {
                    setTasks(viewMode === "active" ? data.filter((task) => task.status !== "done") : data);
                }
            })
            .catch(() => {
                if (!cancelled) {
                    setError("No se pudieron cargar las tareas");
                }
            })
            .finally(() => {
                if (!cancelled) {
                    setIsLoading(false);
                }
            });

        return () => {
            cancelled = true;
        };
    }, [viewMode, statusFilter, priorityFilter]);

    function matchesView(task: Task): boolean {
        if (viewMode === "completed") {
            return task.status === "done";
        }
        if (task.status === "done") {
            return false;
        }
        return statusFilter === "all" || task.status === statusFilter;
    }

    async function handleCreate(input: TaskCreateInput) {
        const created = await createTask(input);
        // Solo se añade a la lista visible si pasa la vista/filtros activos -- si no,
        // el usuario vería aparecer una tarea que su propio filtro debería ocultar.
        if (matchesView(created) && (priorityFilter === "all" || created.priority === priorityFilter)) {
            setTasks((current) => [created, ...current]);
        }
    }

    async function handleUpdate(id: string, input: TaskUpdateInput) {
        const updated = await updateTask(id, input);
        const stillMatches = matchesView(updated) && (priorityFilter === "all" || updated.priority === priorityFilter);

        setTasks((current) =>
            stillMatches ? current.map((task) => (task.id === id ? updated : task)) : current.filter((task) => task.id !== id)
        );
    }

    async function handleDelete(id: string) {
        await deleteTask(id);
        setTasks((current) => current.filter((task) => task.id !== id));
    }

    const sortedTasks = sortTasks(tasks, sortOption);

    return (
        <div>
            {viewMode === "active" && <TaskForm onCreate={handleCreate} goals={goals} />}

            <div className="mb-4 flex flex-wrap items-end gap-4">
                {viewMode === "active" && (
                    <label className="flex flex-col gap-1 text-xs text-zinc-600 dark:text-zinc-400">
                        Estado
                        <select
                            value={statusFilter}
                            onChange={(event) => setStatusFilter(event.target.value as ActiveStatusFilter)}
                            className={selectClass}
                        >
                            <option value="all">Todos</option>
                            <option value="pending">{STATUS_LABELS.pending}</option>
                            <option value="in_progress">{STATUS_LABELS.in_progress}</option>
                        </select>
                    </label>
                )}
                <label className="flex flex-col gap-1 text-xs text-zinc-600 dark:text-zinc-400">
                    Prioridad
                    <select
                        value={priorityFilter}
                        onChange={(event) => setPriorityFilter(event.target.value as PriorityFilter)}
                        className={selectClass}
                    >
                        <option value="all">Todas</option>
                        {Object.entries(PRIORITY_LABELS).map(([value, label]) => (
                            <option key={value} value={value}>
                                {label}
                            </option>
                        ))}
                    </select>
                </label>
                <label className="flex flex-col gap-1 text-xs text-zinc-600 dark:text-zinc-400">
                    Ordenar por
                    <select
                        value={sortOption}
                        onChange={(event) => setSortOption(event.target.value as SortOption)}
                        className={selectClass}
                    >
                        {Object.entries(SORT_LABELS).map(([value, label]) => (
                            <option key={value} value={value}>
                                {label}
                            </option>
                        ))}
                    </select>
                </label>
                <button
                    type="button"
                    onClick={() => setViewMode(viewMode === "active" ? "completed" : "active")}
                    className={secondaryButtonClass}
                >
                    {viewMode === "active" ? "Tareas completadas" : "Volver a tareas activas"}
                </button>
            </div>

            {error && <ErrorBanner message={error} className="mb-4" />}

            {isLoading ? (
                <Spinner label="Cargando tareas..." />
            ) : sortedTasks.length === 0 ? (
                <p className="text-sm text-zinc-500 dark:text-zinc-400">
                    {viewMode === "completed"
                        ? "No tienes tareas completadas todavía."
                        : "No hay tareas que coincidan con el filtro."}
                </p>
            ) : (
                <ul className="list-none p-0">
                    {sortedTasks.map((task) => (
                        <TaskItem key={task.id} task={task} goals={goals} onUpdate={handleUpdate} onDelete={handleDelete} />
                    ))}
                </ul>
            )}
        </div>
    );
}
