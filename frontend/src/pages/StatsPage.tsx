import { useEffect, useState } from "react";
import { ErrorBanner } from "../components/ErrorBanner";
import { SegmentedBar } from "../components/SegmentedBar";
import { Spinner } from "../components/Spinner";
import { StatTile } from "../components/StatTile";
import { fetchStats, type Stats } from "../api/stats";
import { PRIORITY_FILL_CLASSES, PRIORITY_LABELS, STATUS_FILL_CLASSES, STATUS_LABELS } from "../api/tasks";

export function StatsPage() {
    const [stats, setStats] = useState<Stats | null>(null);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        let cancelled = false;

        // Nada de setState síncrono aquí (eslint-plugin-react-hooks: set-state-in-effect
        // -- mismo motivo que en TasksPage/CalendarPage/GoalsPage).
        Promise.resolve().then(() => {
            if (!cancelled) {
                setIsLoading(true);
                setError(null);
            }
        });

        fetchStats()
            .then((data) => {
                if (!cancelled) {
                    setStats(data);
                }
            })
            .catch(() => {
                if (!cancelled) {
                    setError("No se pudieron cargar las estadísticas");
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

    if (isLoading) {
        return <Spinner label="Cargando estadísticas..." />;
    }

    if (error || !stats) {
        return <ErrorBanner message={error ?? "No se pudieron cargar las estadísticas"} />;
    }

    return (
        <div className="space-y-6">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                <StatTile
                    label="Tareas"
                    value={stats.tasks.total}
                    subLabel={`${stats.tasks.overdue} vencida${stats.tasks.overdue === 1 ? "" : "s"}`}
                />
                <StatTile
                    label="Eventos"
                    value={stats.events.total}
                    subLabel={`${stats.events.upcoming} próximos · ${stats.events.next_7_days} en 7 días`}
                />
                <StatTile
                    label="Objetivos"
                    value={stats.goals.total}
                    subLabel={`${stats.goals.overdue} vencidos · ${stats.goals.with_tasks} con tareas`}
                />
            </div>

            <div className="grid grid-cols-1 gap-6 rounded-lg border border-zinc-200 p-4 sm:grid-cols-2 dark:border-zinc-800">
                <SegmentedBar
                    title="Tareas por estado"
                    segments={(Object.keys(STATUS_LABELS) as Array<keyof typeof STATUS_LABELS>).map((status) => ({
                        label: STATUS_LABELS[status],
                        value: stats.tasks.by_status[status],
                        colorClass: STATUS_FILL_CLASSES[status],
                    }))}
                />
                <SegmentedBar
                    title="Tareas por prioridad"
                    segments={(Object.keys(PRIORITY_LABELS) as Array<keyof typeof PRIORITY_LABELS>).map(
                        (priority) => ({
                            label: PRIORITY_LABELS[priority],
                            value: stats.tasks.by_priority[priority],
                            colorClass: PRIORITY_FILL_CLASSES[priority],
                        })
                    )}
                />
            </div>
        </div>
    );
}
