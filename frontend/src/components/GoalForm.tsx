import { useState, type FormEvent } from "react";
import { type GoalCreateInput } from "../api/goals";
import { inputClass, primaryButtonClass } from "../lib/ui";
import { ErrorBanner } from "./ErrorBanner";
import { Spinner } from "./Spinner";

interface GoalFormProps {
    onCreate: (input: GoalCreateInput) => Promise<void>;
}

export function GoalForm({ onCreate }: GoalFormProps) {
    const [title, setTitle] = useState("");
    const [description, setDescription] = useState("");
    const [targetDate, setTargetDate] = useState("");
    const [isSubmitting, setIsSubmitting] = useState(false);
    const [error, setError] = useState<string | null>(null);

    async function handleSubmit(event: FormEvent) {
        event.preventDefault();
        setError(null);
        setIsSubmitting(true);
        try {
            await onCreate({
                title,
                description: description || undefined,
                target_date: targetDate || undefined,
            });
            setTitle("");
            setDescription("");
            setTargetDate("");
        } catch {
            setError("No se pudo crear el objetivo");
        } finally {
            setIsSubmitting(false);
        }
    }

    return (
        <form
            onSubmit={handleSubmit}
            className="mb-5 space-y-2 rounded-lg border border-zinc-200 p-4 dark:border-zinc-800"
        >
            {error && <ErrorBanner message={error} />}
            <div className="flex flex-wrap items-end gap-2">
                <input
                    type="text"
                    placeholder="Título del objetivo"
                    value={title}
                    onChange={(event) => setTitle(event.target.value)}
                    required
                    className={`min-w-40 flex-1 ${inputClass}`}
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
                <button type="submit" disabled={isSubmitting} className={primaryButtonClass}>
                    {isSubmitting && <Spinner />}
                    {isSubmitting ? "Creando..." : "Añadir"}
                </button>
            </div>
            <textarea
                placeholder="Descripción (opcional)"
                value={description}
                onChange={(event) => setDescription(event.target.value)}
                rows={2}
                className={`w-full resize-y ${inputClass}`}
            />
        </form>
    );
}
