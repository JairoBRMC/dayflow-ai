import apiClient from "./client";

export interface Event {
    id: string;
    title: string;
    description: string | null;
    start_time: string;
    end_time: string;
}

export interface EventCreateInput {
    title: string;
    description?: string | null;
    start_time: string;
    end_time: string;
}

export interface EventUpdateInput {
    title?: string;
    description?: string | null;
    start_time?: string;
    end_time?: string;
}

export async function listEvents(): Promise<Event[]> {
    const { data } = await apiClient.get<Event[]>("/events");
    return data;
}

export async function createEvent(input: EventCreateInput): Promise<Event> {
    const { data } = await apiClient.post<Event>("/events", input);
    return data;
}

export async function updateEvent(id: string, input: EventUpdateInput): Promise<Event> {
    const { data } = await apiClient.put<Event>(`/events/${id}`, input);
    return data;
}

export async function deleteEvent(id: string): Promise<void> {
    await apiClient.delete(`/events/${id}`);
}

const pad = (n: number) => String(n).padStart(2, "0");

// start_time/end_time llegan del backend como ISO-8601 en UTC (p. ej.
// "2026-12-01T10:00:00Z"); <input type="datetime-local"> necesita
// "YYYY-MM-DDTHH:mm" en hora LOCAL, sin zona. Estas dos funciones son el único
// sitio que hace esa conversión -- de aquí para fuera, un "datetime" de evento es
// siempre el string local del input o el ISO del backend, nunca un Date a medias.
export function isoToDatetimeLocal(iso: string): string {
    const date = new Date(iso);
    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

export function datetimeLocalToIso(value: string): string {
    return new Date(value).toISOString();
}

// Clave de agrupación por día en hora LOCAL (no UTC: un evento a las 23:30 hora
// local no debe aparecer agrupado en el día siguiente solo porque en UTC ya lo sea).
export function dateKeyFor(iso: string): string {
    const date = new Date(iso);
    return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

export function formatDateHeading(dateKey: string): string {
    const [year, month, day] = dateKey.split("-").map(Number);
    const date = new Date(year, month - 1, day);
    const label = date.toLocaleDateString("es-ES", {
        weekday: "long",
        day: "numeric",
        month: "long",
        year: "numeric",
    });
    return label.charAt(0).toUpperCase() + label.slice(1);
}
