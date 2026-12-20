import { useCallback, useEffect, useRef, useState } from "react";
import AuthScreen from "./components/AuthScreen";
import ChatComposer from "./components/ChatComposer";
import ChatMessage from "./components/ChatMessage";
import ErrorBanner from "./components/ErrorBanner";
import Sidebar from "./components/Sidebar";
import { useAuth } from "./context/AuthContext";
import { useChat } from "./hooks/useChat";
import { useConversations } from "./hooks/useConversations";

export default function App() {
  const authState = useAuth();

  if (authState.loading) {
    return (
      <main className="loading-screen">
        <div className="loading-mark" aria-hidden="true">⚖</div>
        <span className="loading-spinner" />
        <p>Restoring your secure session…</p>
      </main>
    );
  }

  if (!authState.user) {
    return <AuthScreen authError={authState.error} signIn={authState.signIn} />;
  }

  return (
    <Workspace
      key={authState.user.uid}
      userEmail={authState.user.email ?? ""}
      getIdToken={authState.getIdToken}
      signOut={authState.signOut}
    />
  );
}

function Workspace({
  userEmail,
  getIdToken,
  signOut,
}: {
  userEmail: string;
  getIdToken: () => Promise<string>;
  signOut: (notice?: string) => Promise<void>;
}) {
  const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);
  const bottomAnchor = useRef<HTMLDivElement>(null);
  const onUnauthorized = useCallback(() => {
    void signOut("Your sign-in session expired. Please sign in again.");
  }, [signOut]);
  const chat = useChat({ getIdToken, onUnauthorized });
  const conversations = useConversations({
    getIdToken,
    onUnauthorized,
    setMessages: chat.setMessages,
    cancelChat: chat.cancel,
  });

  useEffect(() => {
    void conversations.initialize();
    return () => chat.cancel();
  }, [conversations.initialize, chat.cancel]);

  useEffect(() => {
    bottomAnchor.current?.scrollIntoView({
      behavior: chat.streaming ? "auto" : "smooth",
      block: "end",
    });
  }, [chat.messages, chat.streaming]);

  function handleNewConversation() {
    setMobileSidebarOpen(false);
    void conversations.startNewConversation();
  }

  function handleSelectConversation(threadId: string) {
    setMobileSidebarOpen(false);
    if (threadId !== conversations.activeThreadId) {
      void conversations.openConversation(threadId);
    }
  }

  function handleSend(message: string) {
    if (!conversations.activeThreadId) return;
    void chat.send(conversations.activeThreadId, message).then(() => {
      void conversations.refreshConversations();
    });
  }

  const activeConversation = conversations.conversations.find(
    (conversation) => conversation.thread_id === conversations.activeThreadId,
  );
  const workspaceBusy = conversations.initialLoading || conversations.creating;
  const pageError = conversations.error;
  const accountEmail = conversations.home?.user.email || userEmail;

  return (
    <div className="app-shell">
      <Sidebar
        conversations={conversations.conversations}
        activeThreadId={conversations.activeThreadId}
        userEmail={accountEmail}
        hasMore={conversations.hasMore}
        loadingMore={conversations.loadingMore}
        creating={conversations.creating}
        open={mobileSidebarOpen}
        onClose={() => setMobileSidebarOpen(false)}
        onNew={handleNewConversation}
        onSelect={handleSelectConversation}
        onLoadOlder={() => void conversations.loadOlder()}
        onSignOut={() => void signOut()}
      />

      <main className="workspace-main">
        <header className="workspace-header">
          <button
            className="icon-button mobile-menu-button"
            type="button"
            aria-label="Open conversations"
            onClick={() => setMobileSidebarOpen(true)}
          >
            <MenuIcon />
          </button>
          <div className="header-title-group">
            <span className="header-kicker">LEGAL RESEARCH WORKSPACE</span>
            <h1>{activeConversation?.title || "New conversation"}</h1>
          </div>
          <div className="header-user">
            <span className="header-status-dot" />
            <span>{accountEmail || "Signed in"}</span>
          </div>
        </header>

        {pageError && <ErrorBanner message={pageError} onDismiss={() => conversations.setError(null)} />}
        {chat.error && <ErrorBanner message={chat.error} onDismiss={() => chat.setError(null)} />}

        <section className="chat-area" aria-label="Conversation">
          {workspaceBusy || conversations.historyLoading ? (
            <div className="chat-loading" role="status">
              <span className="loading-spinner" />
              <span>{conversations.historyLoading ? "Loading conversation…" : "Opening your workspace…"}</span>
            </div>
          ) : chat.messages.length === 0 ? (
            <div className="empty-state">
              <div className="empty-state-mark" aria-hidden="true">§</div>
              <p className="eyebrow">A CLEARER STARTING POINT</p>
              <h2>What would you like to research?</h2>
              <p className="empty-copy">
                Ask about Indian law, explore a judgment, or understand a legal concept. Answers are generated for research and should be checked against their sources.
              </p>
              <div className="suggestion-row" aria-hidden="true">
                <span>Explain a legal concept</span>
                <span>Explore a case</span>
                <span>Compare precedents</span>
              </div>
            </div>
          ) : (
            <div className="message-list" role="log" aria-label="Chat messages" aria-live="polite">
              {chat.messages.map((message) => (
                <ChatMessage key={message.id} message={message} />
              ))}
              <div ref={bottomAnchor} />
            </div>
          )}
        </section>

        <ChatComposer
          disabled={!conversations.activeThreadId || workspaceBusy || conversations.historyLoading}
          streaming={chat.streaming}
          onSend={handleSend}
          onCancel={chat.cancel}
        />
      </main>
    </div>
  );
}

function MenuIcon() {
  return <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16" /></svg>;
}
