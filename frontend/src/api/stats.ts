import apiClient from "./client";
import type { TaskPriority, TaskStatus } from "./tasks";

export interface TaskStats {
    total: number;
    by_status: Record<TaskStatus, number>;
    by_priority: Record<TaskPriority, number>;
    overdue: number;
}

export interface EventStats {
    total: number;
    upcoming: number;
    next_7_days: number;
}

export interface GoalStats {
    total: number;
    overdue: number;
    with_tasks: number;
}

export interface Stats {
    tasks: TaskStats;
    events: EventStats;
    goals: GoalStats;
}

export async function fetchStats(): Promise<Stats> {
    const { data } = await apiClient.get<Stats>("/stats");
    return data;
}
