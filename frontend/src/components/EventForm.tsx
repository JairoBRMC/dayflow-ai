import { useState, type FormEvent } from "react";
import { datetimeLocalToIso, type EventCreateInput } from "../api/events";
import "./EventForm.css";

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
        <form className="event-form" onSubmit={handleSubmit}>
            {error && <p className="event-form-error">{error}</p>}
            <div className="event-form-row">
                <input
                    type="text"
                    placeholder="Título del evento"
                    value={title}
                    onChange={(event) => setTitle(event.target.value)}
                    required
                    className="event-form-title"
                />
                <label>
                    Inicio
                    <input
                        type="datetime-local"
                        value={startTime}
                        onChange={(event) => setStartTime(event.target.value)}
                        required
                    />
                </label>
                <label>
                    Fin
                    <input
                        type="datetime-local"
                        value={endTime}
                        onChange={(event) => setEndTime(event.target.value)}
                        required
                    />
                </label>
                <button type="submit" disabled={isSubmitting}>
                    {isSubmitting ? "Creando..." : "Añadir"}
                </button>
            </div>
            <textarea
                placeholder="Descripción (opcional)"
                value={description}
                onChange={(event) => setDescription(event.target.value)}
                rows={2}
            />
        </form>
    );
}
