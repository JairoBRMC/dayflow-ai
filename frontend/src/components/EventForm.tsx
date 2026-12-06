import { useState, type FormEvent } from "react";
import { datetimeLocalToIso, type EventCreateInput } from "../api/events";
import { inputClass, primaryButtonClass } from "../lib/ui";
import { ErrorBanner } from "./ErrorBanner";
import { Spinner } from "./Spinner";

interface EventFormProps {
    onCreate: (input: EventCreateInput) => Promise<void>;
}

export function EventForm({ onCreate }: EventFormProps) {
    const [title, setTitle] = useState("");
    const [description, setDescription] = useState("");
    const [startTime, setStartTime] = useState("");
    const [endTime, setEndTime] = useState("");
    const [isSubmitting, setIsSubmitting] = useState(false);
    const [error, setError] = useState<string | null>(null);

    async function handleSubmit(event: FormEvent) {
        event.preventDefault();
        setError(null);

        if (new Date(endTime) <= new Date(startTime)) {
            setError("La hora de fin debe ser posterior a la de inicio");
            return;
        }

        setIsSubmitting(true);
        try {
            await onCreate({
                title,
                description: description || undefined,
                start_time: datetimeLocalToIso(startTime),
                end_time: datetimeLocalToIso(endTime),
            });
            setTitle("");
            setDescription("");
            setStartTime("");
            setEndTime("");
        } catch {
            setError("No se pudo crear el evento");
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
                    placeholder="Título del evento"
                    value={title}
                    onChange={(event) => setTitle(event.target.value)}
                    required
                    className={`min-w-40 flex-1 ${inputClass}`}
                />
                <label className="flex flex-col gap-1 text-xs text-zinc-600 dark:text-zinc-400">
                    Inicio
                    <input
                        type="datetime-local"
                        value={startTime}
                        onChange={(event) => setStartTime(event.target.value)}
                        required
                        className={inputClass}
                    />
                </label>
                <label className="flex flex-col gap-1 text-xs text-zinc-600 dark:text-zinc-400">
                    Fin
                    <input
                        type="datetime-local"
                        value={endTime}
                        onChange={(event) => setEndTime(event.target.value)}
                        required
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
