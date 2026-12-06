import { Link } from "react-router-dom";
import type { Conversation } from "../api/conversations";
import { primaryButtonClass } from "../lib/ui";
import { Spinner } from "./Spinner";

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
        <aside className="flex w-56 shrink-0 flex-col gap-3 border-r border-zinc-200 pr-4 dark:border-zinc-800">
            <button type="button" onClick={onCreate} disabled={isCreating} className={primaryButtonClass}>
                {isCreating && <Spinner />}
                {isCreating ? "Creando..." : "+ Nueva conversación"}
            </button>

            {isLoading ? (
                <Spinner label="Cargando..." className="text-sm text-zinc-500 dark:text-zinc-400" />
            ) : conversations.length === 0 ? (
                <p className="text-sm text-zinc-500 dark:text-zinc-400">Todavía no tienes conversaciones.</p>
            ) : (
                <ul className="flex flex-col gap-1 overflow-y-auto">
                    {conversations.map((conversation) => (
                        <li
                            key={conversation.id}
                            className={`flex items-center gap-1 rounded-md ${
                                conversation.id === activeId ? "bg-violet-100 dark:bg-violet-950/40" : ""
                            }`}
                        >
                            <Link
                                to={`/chat/${conversation.id}`}
                                className="flex-1 truncate px-2.5 py-2 text-sm text-zinc-800 dark:text-zinc-100"
                            >
                                {conversationLabel(conversation)}
                            </Link>
                            <button
                                type="button"
                                title="Borrar conversación"
                                onClick={(event) => {
                                    event.preventDefault();
                                    onDelete(conversation.id);
                                }}
                                className="rounded-md px-2 py-1 text-base leading-none text-zinc-500 hover:bg-zinc-200 hover:text-zinc-900 dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-50"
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
