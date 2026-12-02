import { useEffect, useRef, useState, type FormEvent } from "react";
import type { Message } from "../api/conversations";
import "./ChatWindow.css";

interface ChatWindowProps {
    messages: Message[];
    isLoadingMessages: boolean;
    isSending: boolean;
    error: string | null;
    onSend: (message: string) => Promise<void>;
}

export function ChatWindow({ messages, isLoadingMessages, isSending, error, onSend }: ChatWindowProps) {
    const [draft, setDraft] = useState("");
    const bottomRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: "smooth" });
    }, [messages, isSending]);

    async function handleSubmit(event: FormEvent) {
        event.preventDefault();
        const message = draft.trim();
        if (!message || isSending) {
            return;
        }
        setDraft("");
        await onSend(message);
    }

    return (
        <div className="chat-window">
            <div className="chat-messages">
                {isLoadingMessages ? (
                    <p className="chat-status">Cargando mensajes...</p>
                ) : messages.length === 0 ? (
                    <p className="chat-status">Escribe algo para empezar la conversación.</p>
                ) : (
                    messages.map((message) => (
                        <div key={message.id} className={`chat-bubble chat-bubble-${message.role}`}>
                            {message.content}
                        </div>
                    ))
                )}
                {isSending && <div className="chat-bubble chat-bubble-assistant chat-bubble-pending">Pensando...</div>}
                <div ref={bottomRef} />
            </div>

            {error && <p className="chat-error">{error}</p>}

            <form className="chat-input-row" onSubmit={handleSubmit}>
                <input
                    type="text"
                    value={draft}
                    onChange={(event) => setDraft(event.target.value)}
                    placeholder="Escribe un mensaje..."
                    disabled={isSending}
                />
                <button type="submit" disabled={isSending || !draft.trim()}>
                    Enviar
                </button>
            </form>
        </div>
    );
}
