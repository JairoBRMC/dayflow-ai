import { useState } from "react";
import { datetimeLocalToIso, isoToDatetimeLocal, type Event, type EventUpdateInput } from "../api/events";
import { dangerTextButtonClass, inputClass, primaryButtonClass, secondaryButtonClass } from "../lib/ui";
import { ErrorBanner } from "./ErrorBanner";
import { Spinner } from "./Spinner";

interface EventItemProps {
    event: Event;
    onUpdate: (id: string, input: EventUpdateInput) => Promise<void>;
    onDelete: (id: string) => Promise<void>;
}

function formatTimeRange(startIso: string, endIso: string): string {
    const timeFormat: Intl.DateTimeFormatOptions = { hour: "2-digit", minute: "2-digit" };
    const start = new Date(startIso).toLocaleTimeString("es-ES", timeFormat);
    const end = new Date(endIso).toLocaleTimeString("es-ES", timeFormat);
    return `${start} – ${end}`;
}

export function EventItem({ event, onUpdate, onDelete }: EventItemProps) {
    const [isEditing, setIsEditing] = useState(false);
    const [title, setTitle] = useState(event.title);
    const [description, setDescription] = useState(event.description ?? "");
    const [startTime, setStartTime] = useState(() => isoToDatetimeLocal(event.start_time));
    const [endTime, setEndTime] = useState(() => isoToDatetimeLocal(event.end_time));
    const [isSaving, setIsSaving] = useState(false);
    const [isDeleting, setIsDeleting] = useState(false);
    const [error, setError] = useState<string | null>(null);

    function startEditing() {
        setTitle(event.title);
        setDescription(event.description ?? "");
        setStartTime(isoToDatetimeLocal(event.start_time));
        setEndTime(isoToDatetimeLocal(event.end_time));
        setError(null);
        setIsEditing(true);
    }

    async function handleSave() {
        setError(null);

        if (new Date(endTime) <= new Date(startTime)) {
            setError("La hora de fin debe ser posterior a la de inicio");
            return;
        }

        setIsSaving(true);
        try {
            await onUpdate(event.id, {
                title,
                description: description || null,
                start_time: datetimeLocalToIso(startTime),
                end_time: datetimeLocalToIso(endTime),
            });
            setIsEditing(false);
        } catch {
            setError("No se pudo guardar el evento");
        } finally {
            setIsSaving(false);
        }
    }

    async function handleDelete() {
        if (!window.confirm(`¿Borrar "${event.title}"?`)) {
            return;
        }
        setIsDeleting(true);
        try {
            await onDelete(event.id);
        } catch {
            setError("No se pudo borrar el evento");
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
                    onChange={(ev) => setTitle(ev.target.value)}
                    className={`w-full font-semibold ${inputClass}`}
                />
                <textarea
                    value={description}
                    onChange={(ev) => setDescription(ev.target.value)}
                    placeholder="Descripción (opcional)"
                    rows={2}
                    className={`w-full resize-y ${inputClass}`}
                />
                <div className="flex flex-wrap gap-2">
                    <label className="flex flex-col gap-1 text-xs text-zinc-600 dark:text-zinc-400">
                        Inicio
                        <input
                            type="datetime-local"
                            value={startTime}
                            onChange={(ev) => setStartTime(ev.target.value)}
                            className={inputClass}
                        />
                    </label>
                    <label className="flex flex-col gap-1 text-xs text-zinc-600 dark:text-zinc-400">
                        Fin
                        <input
                            type="datetime-local"
                            value={endTime}
                            onChange={(ev) => setEndTime(ev.target.value)}
                            className={inputClass}
                        />
                    </label>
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
                <span className="text-sm font-semibold text-violet-600 dark:text-violet-400">
                    {formatTimeRange(event.start_time, event.end_time)}
                </span>
                <span className="font-semibold text-zinc-900 dark:text-zinc-50">{event.title}</span>
            </div>
            {event.description && <p className="text-sm text-zinc-600 dark:text-zinc-400">{event.description}</p>}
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
