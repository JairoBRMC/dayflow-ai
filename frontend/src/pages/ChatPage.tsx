import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ChatWindow } from "../components/ChatWindow";
import { ConversationSidebar } from "../components/ConversationSidebar";
import { ErrorBanner } from "../components/ErrorBanner";
import {
    createConversation,
    deleteConversation,
    getConversation,
    listConversations,
    sendChatMessage,
    type Conversation,
    type Message,
} from "../api/conversations";

export function ChatPage() {
    const { conversationId } = useParams<{ conversationId: string }>();
    const navigate = useNavigate();

    const [conversations, setConversations] = useState<Conversation[]>([]);
    const [isLoadingConversations, setIsLoadingConversations] = useState(true);
    const [isCreating, setIsCreating] = useState(false);

    const [messages, setMessages] = useState<Message[]>([]);
    const [isLoadingMessages, setIsLoadingMessages] = useState(false);
    const [isSending, setIsSending] = useState(false);
    const [chatError, setChatError] = useState<string | null>(null);

    // Lista de conversaciones: se carga una vez y se actualiza localmente al
    // crear/borrar, sin necesidad de refetch.
    useEffect(() => {
        let cancelled = false;
        listConversations()
            .then((data) => {
                if (!cancelled) {
                    setConversations(data);
                }
            })
            .finally(() => {
                if (!cancelled) {
                    setIsLoadingConversations(false);
                }
            });
        return () => {
            cancelled = true;
        };
    }, []);

    // Mensajes de la conversación activa: se recargan cada vez que cambia el id
    // de la URL. Nada de setState síncrono al principio del efecto
    // (eslint-plugin-react-hooks: set-state-in-effect), igual que en TasksPage.
    useEffect(() => {
        let cancelled = false;

        if (!conversationId) {
            Promise.resolve().then(() => {
                if (!cancelled) {
                    setMessages([]);
                }
            });
            return () => {
                cancelled = true;
            };
        }

        Promise.resolve().then(() => {
            if (!cancelled) {
                setIsLoadingMessages(true);
                setChatError(null);
            }
        });

        getConversation(conversationId)
            .then((detail) => {
                if (!cancelled) {
                    setMessages(detail.messages);
                }
            })
            .catch(() => {
                if (!cancelled) {
                    setChatError("No se pudo cargar la conversación");
                }
            })
            .finally(() => {
                if (!cancelled) {
                    setIsLoadingMessages(false);
                }
            });

        return () => {
            cancelled = true;
        };
    }, [conversationId]);

    async function handleCreate() {
        setIsCreating(true);
        try {
            const created = await createConversation();
            setConversations((current) => [created, ...current]);
            navigate(`/chat/${created.id}`);
        } catch {
            setChatError("No se pudo crear la conversación");
        } finally {
            setIsCreating(false);
        }
    }

    async function handleDelete(id: string) {
        if (!window.confirm("¿Borrar esta conversación?")) {
            return;
        }
        try {
            await deleteConversation(id);
            setConversations((current) => current.filter((conversation) => conversation.id !== id));
            if (id === conversationId) {
                navigate("/chat");
            }
        } catch {
            setChatError("No se pudo borrar la conversación");
        }
    }

    async function handleSend(text: string) {
        if (!conversationId) {
            return;
        }
        setChatError(null);

        // El backend solo devuelve la respuesta del asistente (el mensaje del
        // usuario ya lo guardó él mismo antes de llamar a Groq) -- se añade aquí
        // de forma optimista para no esperar a un segundo viaje de ida y vuelta.
        const optimisticUserMessage: Message = {
            id: crypto.randomUUID(),
            role: "user",
            content: text,
            created_at: new Date().toISOString(),
        };
        setMessages((current) => [...current, optimisticUserMessage]);

        setIsSending(true);
        try {
            const reply = await sendChatMessage(conversationId, text);
            setMessages((current) => [...current, reply]);
        } catch {
            // El mensaje del usuario sí quedó guardado en el backend aunque Groq
            // falle -- se deja en la lista, solo se avisa de que falta la respuesta.
            setChatError("No se pudo obtener respuesta. Tu mensaje se guardó, puedes reintentar.");
        } finally {
            setIsSending(false);
        }
    }

    return (
        <div className="flex h-[70vh] gap-4">
            <ConversationSidebar
                conversations={conversations}
                activeId={conversationId}
                isLoading={isLoadingConversations}
                isCreating={isCreating}
                onCreate={handleCreate}
                onDelete={handleDelete}
            />
            {conversationId ? (
                <ChatWindow
                    messages={messages}
                    isLoadingMessages={isLoadingMessages}
                    isSending={isSending}
                    error={chatError}
                    onSend={handleSend}
                />
            ) : (
                <div className="flex flex-1 flex-col items-center justify-center gap-3 p-6 text-center">
                    {chatError && <ErrorBanner message={chatError} />}
                    <p className="text-sm text-zinc-500 dark:text-zinc-400">
                        Selecciona una conversación o crea una nueva para empezar a chatear.
                    </p>
                </div>
            )}
        </div>
    );
}
