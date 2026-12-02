import apiClient from "./client";

export interface Conversation {
    id: string;
    title: string | null;
    created_at: string;
}

export interface Message {
    id: string;
    role: "user" | "assistant";
    content: string;
    created_at: string;
}

export interface ConversationDetail extends Conversation {
    messages: Message[];
}

export async function listConversations(): Promise<Conversation[]> {
    const { data } = await apiClient.get<Conversation[]>("/conversations");
    return data;
}

export async function createConversation(title?: string): Promise<Conversation> {
    const { data } = await apiClient.post<Conversation>("/conversations", { title: title || undefined });
    return data;
}

export async function getConversation(id: string): Promise<ConversationDetail> {
    const { data } = await apiClient.get<ConversationDetail>(`/conversations/${id}`);
    return data;
}

export async function deleteConversation(id: string): Promise<void> {
    await apiClient.delete(`/conversations/${id}`);
}

// Devuelve solo el mensaje del asistente -- el del usuario no vuelve en la
// respuesta porque el backend ya lo guardó antes de llamar a Groq (ver
// POST /conversations/{id}/chat); por eso ChatPage lo añade de forma optimista.
export async function sendChatMessage(conversationId: string, message: string): Promise<Message> {
    const { data } = await apiClient.post<Message>(`/conversations/${conversationId}/chat`, { message });
    return data;
}
