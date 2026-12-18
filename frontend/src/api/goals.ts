import apiClient from "./client";

export interface Goal {
    id: string;
    title: string;
    description: string | null;
    target_date: string | null;
}

export interface GoalCreateInput {
    title: string;
    description?: string | null;
    target_date?: string | null;
}

export interface GoalUpdateInput {
    title?: string;
    description?: string | null;
    target_date?: string | null;
}

export async function listGoals(): Promise<Goal[]> {
    const { data } = await apiClient.get<Goal[]>("/goals");
    return data;
}

export async function createGoal(input: GoalCreateInput): Promise<Goal> {
    const { data } = await apiClient.post<Goal>("/goals", input);
    return data;
}

export async function updateGoal(id: string, input: GoalUpdateInput): Promise<Goal> {
    const { data } = await apiClient.put<Goal>(`/goals/${id}`, input);
    return data;
}

export async function deleteGoal(id: string): Promise<void> {
    await apiClient.delete(`/goals/${id}`);
}
