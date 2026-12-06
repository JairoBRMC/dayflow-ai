import { useState } from "react";
import {
    PRIORITY_BADGE_CLASSES,
    PRIORITY_LABELS,
    STATUS_BADGE_CLASSES,
    STATUS_LABELS,
    type Task,
    type TaskPriority,
    type TaskStatus,
    type TaskUpdateInput,
} from "../api/tasks";
import { dangerTextButtonClass, inputClass, primaryButtonClass, secondaryButtonClass, selectClass } from "../lib/ui";
import { ErrorBanner } from "./ErrorBanner";
import { Spinner } from "./Spinner";

interface TaskItemProps {
    task: Task;
    onUpdate: (id: string, input: TaskUpdateInput) => Promise<void>;
    onDelete: (id: string) => Promise<void>;
}

const STATUSES: TaskStatus[] = ["pending", "in_progress", "done"];
const PRIORITIES: TaskPriority[] = ["low", "medium", "high"];

export function TaskItem({ task, onUpdate, onDelete }: TaskItemProps) {
    const [isEditing, setIsEditing] = useState(false);
    const [title, setTitle] = useState(task.title);
    const [description, setDescription] = useState(task.description ?? "");
    const [status, setStatus] = useState<TaskStatus>(task.status);
    const [priority, setPriority] = useState<TaskPriority>(task.priority);
    const [dueDate, setDueDate] = useState(task.due_date ?? "");
    const [isSaving, setIsSaving] = useState(false);
    const [isDeleting, setIsDeleting] = useState(false);
    const [error, setError] = useState<string | null>(null);

    function startEditing() {
        setTitle(task.title);
        setDescription(task.description ?? "");
        setStatus(task.status);
        setPriority(task.priority);
        setDueDate(task.due_date ?? "");
        setError(null);
        setIsEditing(true);
    }

    async function handleSave() {
        setError(null);
        setIsSaving(true);
        try {
            await onUpdate(task.id, {
                title,
                description: description || null,
                status,
                priority,
                due_date: dueDate || null,
            });
            setIsEditing(false);
        } catch {
            setError("No se pudo guardar la tarea");
        } finally {
            setIsSaving(false);
        }
    }

    async function handleDelete() {
        if (!window.confirm(`¿Borrar "${task.title}"?`)) {
            return;
        }
        setIsDeleting(true);
        try {
            await onDelete(task.id);
        } catch {
            setError("No se pudo borrar la tarea");
            setIsDeleting(false);
        }
    }

    if (isEditing) {
        return (
            <li className="mb-2.5 space-y-2 rounded-lg border border-zinc-200 p-4 dark:border-zinc-800">
                {error && <ErrorBanner message={error} />}
                <input
                    type="text"
                    value={title}
                    onChange={(event) => setTitle(event.target.value)}
                    className={`w-full font-semibold ${inputClass}`}
                />
                <textarea
                    value={description}
                    onChange={(event) => setDescription(event.target.value)}
                    placeholder="Descripción (opcional)"
                    rows={2}
                    className={`w-full resize-y ${inputClass}`}
                />
                <div className="flex flex-wrap gap-2">
                    <select
                        value={status}
                        onChange={(event) => setStatus(event.target.value as TaskStatus)}
                        className={selectClass}
                    >
                        {STATUSES.map((value) => (
                            <option key={value} value={value}>
                                {STATUS_LABELS[value]}
                            </option>
                        ))}
                    </select>
                    <select
                        value={priority}
                        onChange={(event) => setPriority(event.target.value as TaskPriority)}
                        className={selectClass}
                    >
                        {PRIORITIES.map((value) => (
                            <option key={value} value={value}>
                                {PRIORITY_LABELS[value]}
                            </option>
                        ))}
                    </select>
                    <input
                        type="date"
                        value={dueDate}
                        onChange={(event) => setDueDate(event.target.value)}
                        className={inputClass}
                    />
                </div>
                <div className="flex gap-2">
                    <button type="button" onClick={handleSave} disabled={isSaving} className={primaryButtonClass}>
                        {isSaving && <Spinner />}
                        {isSaving ? "Guardando..." : "Guardar"}
                    </button>
                    <button
                        type="button"
                        onClick={() => setIsEditing(false)}
                        disabled={isSaving}
                        className={secondaryButtonClass}
                    >
                        Cancelar
                    </button>
                </div>
            </li>
        );
    }

    return (
        <li className="mb-2.5 space-y-2 rounded-lg border border-zinc-200 p-4 dark:border-zinc-800">
            {error && <ErrorBanner message={error} />}
            <div className="flex flex-wrap items-center gap-2">
                <span className="font-semibold text-zinc-900 dark:text-zinc-50">{task.title}</span>
                <span className={`rounded-full px-2 py-0.5 text-xs whitespace-nowrap ${STATUS_BADGE_CLASSES[task.status]}`}>
                    {STATUS_LABELS[task.status]}
                </span>
                <span className={`rounded-full px-2 py-0.5 text-xs whitespace-nowrap ${PRIORITY_BADGE_CLASSES[task.priority]}`}>
                    {PRIORITY_LABELS[task.priority]}
                </span>
                {task.due_date && (
                    <span className="text-xs text-zinc-500 dark:text-zinc-400">Vence: {task.due_date}</span>
                )}
            </div>
            {task.description && <p className="text-sm text-zinc-600 dark:text-zinc-400">{task.description}</p>}
            <div className="flex gap-2">
                <button type="button" onClick={startEditing} className={secondaryButtonClass}>
                    Editar
                </button>
                <button type="button" onClick={handleDelete} disabled={isDeleting} className={dangerTextButtonClass}>
                    {isDeleting && <Spinner />}
                    {isDeleting ? "Borrando..." : "Borrar"}
                </button>
            </div>
        </li>
    );
}
