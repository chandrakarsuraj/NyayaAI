import { useCallback, useRef, useState } from "react";
import { ApiError, streamChat, type TokenProvider } from "../services/api";
import type { ChatMessageView } from "../types/chat";

interface UseChatOptions {
  getIdToken: TokenProvider;
  onUnauthorized: () => void;
}

function messageId(): string {
  return `local-${crypto.randomUUID()}`;
}

export function useChat({ getIdToken, onUnauthorized }: UseChatOptions) {
  const [messages, setMessages] = useState<ChatMessageView[]>([]);
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const controllerRef = useRef<AbortController | null>(null);

  const cancel = useCallback(() => {
    controllerRef.current?.abort();
    controllerRef.current = null;
    setStreaming(false);
  }, []);

  const send = useCallback(
    async (threadId: string, text: string) => {
      const message = text.trim();
      if (!message || controllerRef.current) return;

      const controller = new AbortController();
      const userMessageId = messageId();
      const assistantMessageId = messageId();
      controllerRef.current = controller;
      setError(null);
      setStreaming(true);
      setMessages((current) => [
        ...current,
        { id: userMessageId, role: "user", content: message },
        { id: assistantMessageId, role: "assistant", content: "" },
      ]);

      try {
        await streamChat({
          getIdToken,
          threadId,
          message,
          signal: controller.signal,
          onData: (textChunk) => {
            setMessages((current) =>
              current.map((item) =>
                item.id === assistantMessageId
                  ? { ...item, content: `${String(item.content)}${textChunk}` }
                  : item,
              ),
            );
          },
        });
      } catch (reason) {
        if (controller.signal.aborted) return;
        if (reason instanceof ApiError && reason.status === 401) onUnauthorized();
        const messageText = reason instanceof Error ? reason.message : "Chat request failed.";
        setError(messageText);
        setMessages((current) =>
          current.filter(
            (item) => item.id !== assistantMessageId || String(item.content).length > 0,
          ),
        );
      } finally {
        if (controllerRef.current === controller) {
          controllerRef.current = null;
          setStreaming(false);
        }
      }
    },
    [getIdToken, onUnauthorized],
  );

  return { messages, setMessages, streaming, error, setError, send, cancel };
}
