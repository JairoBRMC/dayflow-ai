import { useState } from "react";
import { type Goal, type GoalUpdateInput } from "../api/goals";
import { dangerTextButtonClass, inputClass, primaryButtonClass, secondaryButtonClass } from "../lib/ui";
import { ErrorBanner } from "./ErrorBanner";
import { Spinner } from "./Spinner";

interface GoalItemProps {
    goal: Goal;
    onUpdate: (id: string, input: GoalUpdateInput) => Promise<void>;
    onDelete: (id: string) => Promise<void>;
}

export function GoalItem({ goal, onUpdate, onDelete }: GoalItemProps) {
    const [isEditing, setIsEditing] = useState(false);
    const [title, setTitle] = useState(goal.title);
    const [description, setDescription] = useState(goal.description ?? "");
    const [targetDate, setTargetDate] = useState(goal.target_date ?? "");
    const [isSaving, setIsSaving] = useState(false);
    const [isDeleting, setIsDeleting] = useState(false);
    const [error, setError] = useState<string | null>(null);

    function startEditing() {
        setTitle(goal.title);
        setDescription(goal.description ?? "");
        setTargetDate(goal.target_date ?? "");
        setError(null);
        setIsEditing(true);
    }

    async function handleSave() {
        setError(null);
        setIsSaving(true);
        try {
            await onUpdate(goal.id, {
                title,
                description: description || null,
                target_date: targetDate || null,
            });
            setIsEditing(false);
        } catch {
            setError("No se pudo guardar el objetivo");
        } finally {
            setIsSaving(false);
        }
    }

    async function handleDelete() {
        if (!window.confirm(`¿Borrar "${goal.title}"? Las tareas agrupadas bajo él no se borran, solo se desagrupan.`)) {
            return;
        }
        setIsDeleting(true);
        try {
            await onDelete(goal.id);
        } catch {
            setError("No se pudo borrar el objetivo");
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
                <label className="flex flex-col gap-1 text-xs text-zinc-600 dark:text-zinc-400">
                    Fecha objetivo
                    <input
                        type="date"
                        value={targetDate}
                        onChange={(event) => setTargetDate(event.target.value)}
                        className={inputClass}
                    />
                </label>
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
                <span className="font-semibold text-zinc-900 dark:text-zinc-50">{goal.title}</span>
                {goal.target_date && (
                    <span className="text-xs text-zinc-500 dark:text-zinc-400">Fecha objetivo: {goal.target_date}</span>
                )}
            </div>
            {goal.description && <p className="text-sm text-zinc-600 dark:text-zinc-400">{goal.description}</p>}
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
