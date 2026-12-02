import { useState } from "react";
import { datetimeLocalToIso, isoToDatetimeLocal, type Event, type EventUpdateInput } from "../api/events";
import "./EventItem.css";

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
            <li className="event-item event-item-editing">
                {error && <p className="event-item-error">{error}</p>}
                <input
                    type="text"
                    value={title}
                    onChange={(ev) => setTitle(ev.target.value)}
                    className="event-item-title-input"
                />
                <textarea
                    value={description}
                    onChange={(ev) => setDescription(ev.target.value)}
                    placeholder="Descripción (opcional)"
                    rows={2}
                />
                <div className="event-item-row">
                    <label>
                        Inicio
                        <input type="datetime-local" value={startTime} onChange={(ev) => setStartTime(ev.target.value)} />
                    </label>
                    <label>
                        Fin
                        <input type="datetime-local" value={endTime} onChange={(ev) => setEndTime(ev.target.value)} />
                    </label>
                </div>
                <div className="event-item-actions">
                    <button type="button" onClick={handleSave} disabled={isSaving}>
                        {isSaving ? "Guardando..." : "Guardar"}
                    </button>
                    <button type="button" onClick={() => setIsEditing(false)} disabled={isSaving}>
                        Cancelar
                    </button>
                </div>
            </li>
        );
    }

    return (
        <li className="event-item">
            {error && <p className="event-item-error">{error}</p>}
            <div className="event-item-main">
                <span className="event-item-time">{formatTimeRange(event.start_time, event.end_time)}</span>
                <span className="event-item-title">{event.title}</span>
            </div>
            {event.description && <p className="event-item-description">{event.description}</p>}
            <div className="event-item-actions">
                <button type="button" onClick={startEditing}>
                    Editar
                </button>
                <button type="button" onClick={handleDelete} disabled={isDeleting}>
                    {isDeleting ? "Borrando..." : "Borrar"}
                </button>
            </div>
        </li>
    );
}
