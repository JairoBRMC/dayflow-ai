import { Link } from "react-router-dom";
import type { Conversation } from "../api/conversations";
import "./ConversationSidebar.css";

interface ConversationSidebarProps {
    conversations: Conversation[];
    activeId: string | undefined;
    isLoading: boolean;
    isCreating: boolean;
    onCreate: () => void;
    onDelete: (id: string) => void;
}

function conversationLabel(conversation: Conversation): string {
    return conversation.title || `Conversación del ${new Date(conversation.created_at).toLocaleDateString("es-ES")}`;
}

export function ConversationSidebar({
    conversations,
    activeId,
    isLoading,
    isCreating,
    onCreate,
    onDelete,
}: ConversationSidebarProps) {
    return (
        <aside className="conversation-sidebar">
            <button type="button" className="conversation-new" onClick={onCreate} disabled={isCreating}>
                {isCreating ? "Creando..." : "+ Nueva conversación"}
            </button>

            {isLoading ? (
                <p className="conversation-sidebar-status">Cargando...</p>
            ) : conversations.length === 0 ? (
                <p className="conversation-sidebar-status">Todavía no tienes conversaciones.</p>
            ) : (
                <ul className="conversation-list">
                    {conversations.map((conversation) => (
                        <li key={conversation.id} className={conversation.id === activeId ? "active" : ""}>
                            <Link to={`/chat/${conversation.id}`} className="conversation-link">
                                {conversationLabel(conversation)}
                            </Link>
                            <button
                                type="button"
                                className="conversation-delete"
                                title="Borrar conversación"
                                onClick={(event) => {
                                    event.preventDefault();
                                    onDelete(conversation.id);
                                }}
                            >
                                ×
                            </button>
                        </li>
                    ))}
                </ul>
            )}
        </aside>
    );
}
