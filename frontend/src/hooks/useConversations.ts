import { useCallback, useRef, useState, type Dispatch, type SetStateAction } from "react";
import { ApiError, createConversation, getConversation, getHome, listConversations, type TokenProvider } from "../services/api";
import type { ConversationMetadata, HomeResponse } from "../types/api";
import { toChatMessages, type ChatMessageView } from "../types/chat";

interface UseConversationsOptions {
  getIdToken: TokenProvider;
  onUnauthorized: () => void;
  setMessages: Dispatch<SetStateAction<ChatMessageView[]>>;
  cancelChat: () => void;
}

function uniqueConversations(items: ConversationMetadata[]): ConversationMetadata[] {
  const seen = new Set<string>();
  return items.filter((item) => {
    if (seen.has(item.thread_id)) return false;
    seen.add(item.thread_id);
    return true;
  });
}

export function useConversations({
  getIdToken,
  onUnauthorized,
  setMessages,
  cancelChat,
}: UseConversationsOptions) {
  const [home, setHome] = useState<HomeResponse | null>(null);
  const [conversations, setConversations] = useState<ConversationMetadata[]>([]);
  const [activeThreadId, setActiveThreadId] = useState<string | null>(null);
  const [total, setTotal] = useState(0);
  const [nextOffset, setNextOffset] = useState(0);
  const [initialLoading, setInitialLoading] = useState(true);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [creating, setCreating] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const historyRequestId = useRef(0);
  const initializationStarted = useRef(false);

  const handleError = useCallback(
    (reason: unknown, fallback: string) => {
      if (reason instanceof ApiError && reason.status === 401) onUnauthorized();
      setError(reason instanceof Error ? reason.message : fallback);
    },
    [onUnauthorized],
  );

  const openConversation = useCallback(
    async (threadId: string) => {
      const requestId = ++historyRequestId.current;
      cancelChat();
      setActiveThreadId(threadId);
      setHistoryLoading(true);
      setError(null);
      setMessages([]);
      try {
        const history = await getConversation(getIdToken, threadId);
        if (requestId === historyRequestId.current) {
          setMessages(toChatMessages(history.messages));
        }
      } catch (reason) {
        if (requestId === historyRequestId.current) {
          handleError(reason, "Could not load conversation history.");
        }
      } finally {
        if (requestId === historyRequestId.current) setHistoryLoading(false);
      }
    },
    [cancelChat, getIdToken, handleError, setMessages],
  );

  const initialize = useCallback(async () => {
    if (initializationStarted.current) return;
    initializationStarted.current = true;
    setInitialLoading(true);
    setError(null);
    try {
      const [homeResponse, page] = await Promise.all([
        getHome(getIdToken),
        listConversations(getIdToken, 0, 100),
      ]);
      setHome(homeResponse);
      setConversations(page.conversations);
      setTotal(page.total);
      setNextOffset(page.offset + page.conversations.length);

      if (page.conversations.length > 0) {
        await openConversation(page.conversations[0].thread_id);
      } else {
        setCreating(true);
        const conversation = await createConversation(getIdToken);
        setConversations([conversation]);
        setTotal(1);
        setNextOffset(1);
        setActiveThreadId(conversation.thread_id);
        setMessages([]);
      }
    } catch (reason) {
      initializationStarted.current = false;
      handleError(reason, "Could not open your NyayaAI workspace.");
    } finally {
      setCreating(false);
      setInitialLoading(false);
    }
  }, [getIdToken, handleError, openConversation, setMessages]);

  const startNewConversation = useCallback(async () => {
    historyRequestId.current += 1;
    cancelChat();
    setCreating(true);
    setError(null);
    try {
      const conversation = await createConversation(getIdToken);
      setConversations((current) =>
        uniqueConversations([conversation, ...current]),
      );
      setTotal((current) => Math.max(current + 1, conversations.length + 1));
      setActiveThreadId(conversation.thread_id);
      setMessages([]);
    } catch (reason) {
      handleError(reason, "Could not create a new conversation.");
    } finally {
      setCreating(false);
    }
  }, [cancelChat, conversations.length, getIdToken, handleError, setMessages]);

  const loadOlder = useCallback(async () => {
    if (loadingMore || nextOffset >= total) return;
    setLoadingMore(true);
    setError(null);
    try {
      const page = await listConversations(getIdToken, nextOffset, 100);
      setConversations((current) => uniqueConversations([...current, ...page.conversations]));
      setTotal(page.total);
      setNextOffset(page.offset + page.conversations.length);
    } catch (reason) {
      handleError(reason, "Could not load older conversations.");
    } finally {
      setLoadingMore(false);
    }
  }, [getIdToken, handleError, loadingMore, nextOffset, total]);

  const refreshConversations = useCallback(async () => {
    try {
      const page = await listConversations(getIdToken, 0, 100);
      setConversations((current) =>
        uniqueConversations([...page.conversations, ...current]),
      );
      setTotal(page.total);
      setNextOffset(Math.max(nextOffset, page.conversations.length));
    } catch (reason) {
      handleError(reason, "Could not refresh conversations.");
    }
  }, [getIdToken, handleError, nextOffset]);

  return {
    home,
    conversations,
    activeThreadId,
    total,
    initialLoading,
    historyLoading,
    creating,
    loadingMore,
    hasMore: nextOffset < total,
    error,
    setError,
    initialize,
    openConversation,
    startNewConversation,
    loadOlder,
    refreshConversations,
  };
}
