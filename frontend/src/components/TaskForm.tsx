import { useState, type FormEvent } from "react";
import { type Goal } from "../api/goals";
import { PRIORITY_LABELS, type TaskCreateInput, type TaskPriority } from "../api/tasks";
import { inputClass, primaryButtonClass, selectClass } from "../lib/ui";
import { ErrorBanner } from "./ErrorBanner";
import { Spinner } from "./Spinner";

interface TaskFormProps {
    onCreate: (input: TaskCreateInput) => Promise<void>;
    goals: Goal[];
}

const PRIORITIES: TaskPriority[] = ["low", "medium", "high"];
const NO_GOAL = "";

export function TaskForm({ onCreate, goals }: TaskFormProps) {
    const [title, setTitle] = useState("");
    const [description, setDescription] = useState("");
    const [priority, setPriority] = useState<TaskPriority>("medium");
    const [dueDate, setDueDate] = useState("");
    const [goalId, setGoalId] = useState(NO_GOAL);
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
                priority,
                due_date: dueDate || undefined,
                goal_id: goalId || undefined,
            });
            setTitle("");
            setDescription("");
            setPriority("medium");
            setDueDate("");
            setGoalId(NO_GOAL);
        } catch {
            setError("No se pudo crear la tarea");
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
            <div className="flex flex-wrap gap-2">
                <input
                    type="text"
                    placeholder="Título de la tarea"
                    value={title}
                    onChange={(event) => setTitle(event.target.value)}
                    required
                    className={`min-w-40 flex-1 ${inputClass}`}
                />
                <select
                    value={priority}
                    onChange={(event) => setPriority(event.target.value as TaskPriority)}
                    className={selectClass}
                >
                    {PRIORITIES.map((value) => (
                        <option key={value} value={value}>
                            {PRIORITY_LABELS[value]}
                        </option>
                    ))}
                </select>
                <input
                    type="date"
                    value={dueDate}
                    onChange={(event) => setDueDate(event.target.value)}
                    className={inputClass}
                />
                <select
                    value={goalId}
                    onChange={(event) => setGoalId(event.target.value)}
                    className={selectClass}
                >
                    <option value={NO_GOAL}>Sin objetivo</option>
                    {goals.map((goal) => (
                        <option key={goal.id} value={goal.id}>
                            {goal.title}
                        </option>
                    ))}
                </select>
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
