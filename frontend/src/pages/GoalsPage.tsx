import { useEffect, useState } from "react";
import { ErrorBanner } from "../components/ErrorBanner";
import { GoalForm } from "../components/GoalForm";
import { GoalItem } from "../components/GoalItem";
import { Spinner } from "../components/Spinner";
import {
    createGoal,
    deleteGoal,
    listGoals,
    updateGoal,
    type Goal,
    type GoalCreateInput,
    type GoalUpdateInput,
} from "../api/goals";

export function GoalsPage() {
    const [goals, setGoals] = useState<Goal[]>([]);
    const [isLoading, setIsLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        let cancelled = false;

        // Nada de setState síncrono aquí (eslint-plugin-react-hooks: set-state-in-effect
        // -- mismo motivo que en TasksPage/CalendarPage/AuthContext).
        Promise.resolve().then(() => {
            if (!cancelled) {
                setIsLoading(true);
                setError(null);
            }
        });

        listGoals()
            .then((data) => {
                if (!cancelled) {
                    setGoals(data);
                }
            })
            .catch(() => {
                if (!cancelled) {
                    setError("No se pudieron cargar los objetivos");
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

    async function handleCreate(input: GoalCreateInput) {
        const created = await createGoal(input);
        setGoals((current) => [created, ...current]);
    }

    async function handleUpdate(id: string, input: GoalUpdateInput) {
        const updated = await updateGoal(id, input);
        setGoals((current) => current.map((goal) => (goal.id === id ? updated : goal)));
    }

    async function handleDelete(id: string) {
        await deleteGoal(id);
        setGoals((current) => current.filter((goal) => goal.id !== id));
    }

    return (
        <div>
            <GoalForm onCreate={handleCreate} />

            {error && <ErrorBanner message={error} className="mb-4" />}

            {isLoading ? (
                <Spinner label="Cargando objetivos..." />
            ) : goals.length === 0 ? (
                <p className="text-sm text-zinc-500 dark:text-zinc-400">No hay objetivos todavía.</p>
            ) : (
                <ul className="list-none p-0">
                    {goals.map((goal) => (
                        <GoalItem key={goal.id} goal={goal} onUpdate={handleUpdate} onDelete={handleDelete} />
                    ))}
                </ul>
            )}
        </div>
    );
}
