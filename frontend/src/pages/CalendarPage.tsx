import { useEffect, useState } from "react";
import { ErrorBanner } from "../components/ErrorBanner";
import { EventForm } from "../components/EventForm";
import { EventItem } from "../components/EventItem";
import { Spinner } from "../components/Spinner";
import {
    createEvent,
    dateKeyFor,
    deleteEvent,
    formatDateHeading,
    listEvents,
    updateEvent,
    type Event,
    type EventCreateInput,
    type EventUpdateInput,
} from "../api/events";

function groupByDate(events: Event[]): [string, Event[]][] {
    const groups = new Map<string, Event[]>();
    for (const event of events) {
        const key = dateKeyFor(event.start_time);
        const group = groups.get(key);
        if (group) {
            group.push(event);
        } else {
            groups.set(key, [event]);
        }
    }
    // GET /events ya devuelve los eventos ordenados por start_time, así que el
    // propio Map conserva el orden de inserción -- no hace falta ordenar aquí.
    return Array.from(groups.entries());
}

export function CalendarPage() {
    const [events, setEvents] = useState<Event[]>([]);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        let cancelled = false;

        // Nada de setState síncrono aquí (eslint-plugin-react-hooks: set-state-in-effect
        // -- mismo motivo que en TasksPage/AuthContext).
        Promise.resolve().then(() => {
            if (!cancelled) {
                setIsLoading(true);
                setError(null);
            }
        });

        listEvents()
            .then((data) => {
                if (!cancelled) {
                    setEvents(data);
                }
            })
            .catch(() => {
                if (!cancelled) {
                    setError("No se pudieron cargar los eventos");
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
    }, []);

    async function handleCreate(input: EventCreateInput) {
        const created = await createEvent(input);
        setEvents((current) =>
            [...current, created].sort((a, b) => a.start_time.localeCompare(b.start_time))
        );
    }

    async function handleUpdate(id: string, input: EventUpdateInput) {
        const updated = await updateEvent(id, input);
        setEvents((current) =>
            current
                .map((event) => (event.id === id ? updated : event))
                .sort((a, b) => a.start_time.localeCompare(b.start_time))
        );
    }

    async function handleDelete(id: string) {
        await deleteEvent(id);
        setEvents((current) => current.filter((event) => event.id !== id));
    }

    const groups = groupByDate(events);

    return (
        <div>
            <EventForm onCreate={handleCreate} />

            {error && <ErrorBanner message={error} className="mb-4" />}

            {isLoading ? (
                <Spinner label="Cargando eventos..." />
            ) : groups.length === 0 ? (
                <p className="text-sm text-zinc-500 dark:text-zinc-400">No hay eventos todavía.</p>
            ) : (
                groups.map(([dateKey, dayEvents]) => (
                    <section key={dateKey} className="mb-5">
                        <h2 className="mb-2 border-b border-zinc-200 pb-1.5 text-base font-semibold text-zinc-900 dark:border-zinc-800 dark:text-zinc-50">
                            {formatDateHeading(dateKey)}
                        </h2>
                        <ul className="list-none p-0">
                            {dayEvents.map((event) => (
                                <EventItem key={event.id} event={event} onUpdate={handleUpdate} onDelete={handleDelete} />
                            ))}
                        </ul>
                    </section>
                ))
            )}
        </div>
    );
}
