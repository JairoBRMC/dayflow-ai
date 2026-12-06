import { useEffect, useRef, useState, type FormEvent } from "react";
import type { Message } from "../api/conversations";
import { inputClass, primaryButtonClass } from "../lib/ui";
import { ErrorBanner } from "./ErrorBanner";
import { Spinner } from "./Spinner";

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
        <div className="flex max-h-[70vh] min-h-[480px] flex-1 flex-col">
            <div className="flex flex-1 flex-col gap-2.5 overflow-y-auto p-1 pb-3">
                {isLoadingMessages ? (
                    <Spinner label="Cargando mensajes..." className="text-sm text-zinc-500 dark:text-zinc-400" />
                ) : messages.length === 0 ? (
                    <p className="text-sm text-zinc-500 dark:text-zinc-400">
                        Escribe algo para empezar la conversación.
                    </p>
                ) : (
                    messages.map((message) => (
                        <div
                            key={message.id}
                            className={`max-w-[70%] rounded-xl px-3 py-2 text-sm whitespace-pre-wrap ${
                                message.role === "user"
                                    ? "self-end rounded-br-sm bg-violet-600 text-white"
                                    : "self-start rounded-bl-sm bg-zinc-100 text-zinc-900 dark:bg-zinc-800 dark:text-zinc-50"
                            }`}
                        >
                            {message.content}
                        </div>
                    ))
                )}
                {isSending && (
                    <div className="self-start rounded-xl rounded-bl-sm bg-zinc-100 px-3 py-2 dark:bg-zinc-800">
                        <Spinner label="Pensando..." className="text-sm text-zinc-500 dark:text-zinc-400" />
                    </div>
                )}
                <div ref={bottomRef} />
            </div>

            {error && <ErrorBanner message={error} className="mb-2" />}

            <form onSubmit={handleSubmit} className="flex gap-2 border-t border-zinc-200 pt-2 dark:border-zinc-800">
                <input
                    type="text"
                    value={draft}
                    onChange={(event) => setDraft(event.target.value)}
                    placeholder="Escribe un mensaje..."
                    disabled={isSending}
                    className={`flex-1 ${inputClass}`}
                />
                <button type="submit" disabled={isSending || !draft.trim()} className={primaryButtonClass}>
                    Enviar
                </button>
            </form>
        </div>
    );
}
