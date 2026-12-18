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
    type TaskStatus,
    type TaskUpdateInput,
} from "../api/tasks";
import { selectClass } from "../lib/ui";

type StatusFilter = TaskStatus | "all";
type PriorityFilter = TaskPriority | "all";

export function TasksPage() {
    const [tasks, setTasks] = useState<Task[]>([]);
    const [goals, setGoals] = useState<Goal[]>([]);
    const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");
    const [priorityFilter, setPriorityFilter] = useState<PriorityFilter>("all");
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

        listTasks({
            status: statusFilter === "all" ? undefined : statusFilter,
            priority: priorityFilter === "all" ? undefined : priorityFilter,
        })
            .then((data) => {
                if (!cancelled) {
                    setTasks(data);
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
    }, [statusFilter, priorityFilter]);

    async function handleCreate(input: TaskCreateInput) {
        const created = await createTask(input);
        // Solo se añade a la lista visible si pasa los filtros activos -- si no, el
        // usuario vería aparecer una tarea que su propio filtro debería ocultar.
        if (
            (statusFilter === "all" || created.status === statusFilter) &&
            (priorityFilter === "all" || created.priority === priorityFilter)
        ) {
            setTasks((current) => [created, ...current]);
        }
    }

    async function handleUpdate(id: string, input: TaskUpdateInput) {
        const updated = await updateTask(id, input);
        const stillMatchesFilters =
            (statusFilter === "all" || updated.status === statusFilter) &&
            (priorityFilter === "all" || updated.priority === priorityFilter);

        setTasks((current) =>
            stillMatchesFilters
                ? current.map((task) => (task.id === id ? updated : task))
                : current.filter((task) => task.id !== id)
        );
    }

    async function handleDelete(id: string) {
        await deleteTask(id);
        setTasks((current) => current.filter((task) => task.id !== id));
    }

    return (
        <div>
            <TaskForm onCreate={handleCreate} goals={goals} />

            <div className="mb-4 flex gap-4">
                <label className="flex flex-col gap-1 text-xs text-zinc-600 dark:text-zinc-400">
                    Estado
                    <select
                        value={statusFilter}
                        onChange={(event) => setStatusFilter(event.target.value as StatusFilter)}
                        className={selectClass}
                    >
                        <option value="all">Todos</option>
                        {Object.entries(STATUS_LABELS).map(([value, label]) => (
                            <option key={value} value={value}>
                                {label}
                            </option>
                        ))}
                    </select>
                </label>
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
            </div>

            {error && <ErrorBanner message={error} className="mb-4" />}

            {isLoading ? (
                <Spinner label="Cargando tareas..." />
            ) : tasks.length === 0 ? (
                <p className="text-sm text-zinc-500 dark:text-zinc-400">No hay tareas que coincidan con el filtro.</p>
            ) : (
                <ul className="list-none p-0">
                    {tasks.map((task) => (
                        <TaskItem key={task.id} task={task} goals={goals} onUpdate={handleUpdate} onDelete={handleDelete} />
                    ))}
                </ul>
            )}
        </div>
    );
}
