import apiClient from "./client";

export type TaskStatus = "pending" | "in_progress" | "done";
export type TaskPriority = "low" | "medium" | "high";

export interface Task {
    id: string;
    title: string;
    description: string | null;
    status: TaskStatus;
    priority: TaskPriority;
    due_date: string | null;
    goal_id: string | null;
}

export interface TaskFilters {
    status?: TaskStatus;
    priority?: TaskPriority;
}

export interface TaskCreateInput {
    title: string;
    description?: string | null;
    priority?: TaskPriority;
    due_date?: string | null;
    goal_id?: string | null;
}

export interface TaskUpdateInput {
    title?: string;
    description?: string | null;
    status?: TaskStatus;
    priority?: TaskPriority;
    due_date?: string | null;
    goal_id?: string | null;
}

export const STATUS_LABELS: Record<TaskStatus, string> = {
    pending: "Pendiente",
    in_progress: "En progreso",
    done: "Hecha",
};

export const PRIORITY_LABELS: Record<TaskPriority, string> = {
    low: "Baja",
    medium: "Media",
    high: "Alta",
};

// Mismo principio que las etiquetas: un único sitio que mapea cada valor del
// backend a su estilo visual, para que los badges de TaskItem no se desincronicen.
export const STATUS_BADGE_CLASSES: Record<TaskStatus, string> = {
    pending: "bg-zinc-100 text-zinc-700 dark:bg-zinc-800 dark:text-zinc-300",
    in_progress: "bg-blue-100 text-blue-700 dark:bg-blue-950/50 dark:text-blue-300",
    done: "bg-emerald-100 text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300",
};

export const PRIORITY_BADGE_CLASSES: Record<TaskPriority, string> = {
    low: "bg-zinc-100 text-zinc-600 dark:bg-zinc-800 dark:text-zinc-400",
    medium: "bg-amber-100 text-amber-700 dark:bg-amber-950/50 dark:text-amber-300",
    high: "bg-rose-100 text-rose-700 dark:bg-rose-950/50 dark:text-rose-300",
};

// Mismas familias de color que los badges de arriba (zinc/blue/emerald,
// zinc/amber/rose), pero como relleno sólido para las barras segmentadas de
// StatsPage -- así un status/priority se reconoce por color en toda la app.
export const STATUS_FILL_CLASSES: Record<TaskStatus, string> = {
    pending: "bg-zinc-400 dark:bg-zinc-500",
    in_progress: "bg-blue-500",
    done: "bg-emerald-500",
};

export const PRIORITY_FILL_CLASSES: Record<TaskPriority, string> = {
    low: "bg-zinc-400 dark:bg-zinc-500",
    medium: "bg-amber-500",
    high: "bg-rose-500",
};

export async function listTasks(filters: TaskFilters = {}): Promise<Task[]> {
    const { data } = await apiClient.get<Task[]>("/tasks", { params: filters });
    return data;
}

export async function createTask(input: TaskCreateInput): Promise<Task> {
    const { data } = await apiClient.post<Task>("/tasks", input);
    return data;
}

export async function updateTask(id: string, input: TaskUpdateInput): Promise<Task> {
    const { data } = await apiClient.put<Task>(`/tasks/${id}`, input);
    return data;
}

export async function deleteTask(id: string): Promise<void> {
    await apiClient.delete(`/tasks/${id}`);
}
