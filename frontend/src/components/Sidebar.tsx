import type { ConversationMetadata } from "../types/api";

interface SidebarProps {
  conversations: ConversationMetadata[];
  activeThreadId: string | null;
  userEmail: string;
  hasMore: boolean;
  loadingMore: boolean;
  creating: boolean;
  open: boolean;
  onClose: () => void;
  onNew: () => void;
  onSelect: (threadId: string) => void;
  onLoadOlder: () => void;
  onSignOut: () => void;
}

export default function Sidebar({
  conversations,
  activeThreadId,
  userEmail,
  hasMore,
  loadingMore,
  creating,
  open,
  onClose,
  onNew,
  onSelect,
  onLoadOlder,
  onSignOut,
}: SidebarProps) {
  return (
    <>
      <button
        className={`sidebar-scrim${open ? " is-visible" : ""}`}
        aria-label="Close navigation"
        tabIndex={open ? 0 : -1}
        onClick={onClose}
      />
      <aside className={`sidebar${open ? " is-open" : ""}`} aria-label="Conversation navigation">
        <div className="sidebar-brand">
          <div className="brand-mark brand-mark-small" aria-hidden="true">⚖</div>
          <div>
            <strong>NyayaAI</strong>
            <span>Legal research</span>
          </div>
          <button className="icon-button sidebar-close" type="button" aria-label="Close menu" onClick={onClose}>
            <CloseIcon />
          </button>
        </div>

        <button className="new-chat-button" type="button" onClick={onNew} disabled={creating}>
          <span className="plus-mark" aria-hidden="true">＋</span>
          {creating ? "Starting chat…" : "New conversation"}
        </button>

        <div className="conversation-section-heading">
          <span>Recent conversations</span>
          <span className="conversation-count">{conversations.length}</span>
        </div>
        <nav className="conversation-list" aria-label="Recent conversations">
          {conversations.length === 0 ? (
            <p className="sidebar-empty">Your conversations will appear here.</p>
          ) : (
            conversations.map((conversation) => {
              const selected = conversation.thread_id === activeThreadId;
              return (
                <button
                  key={conversation.thread_id}
                  className={`conversation-item${selected ? " is-active" : ""}`}
                  type="button"
                  aria-current={selected ? "page" : undefined}
                  onClick={() => onSelect(conversation.thread_id)}
                  title={conversation.title}
                >
                  <span className="conversation-dot" aria-hidden="true" />
                  <span className="conversation-title">{conversation.title || "New Chat"}</span>
                </button>
              );
            })
          )}
        </nav>

        {hasMore && (
          <button className="load-older-button" type="button" onClick={onLoadOlder} disabled={loadingMore}>
            {loadingMore ? "Loading…" : "Load older conversations"}
          </button>
        )}

        <div className="sidebar-footer">
          <div className="user-avatar" aria-hidden="true">{userEmail.charAt(0).toUpperCase() || "N"}</div>
          <div className="user-details" title={userEmail}>
            <span className="user-name">{userEmail || "Signed in"}</span>
            <span className="user-caption">Google account</span>
          </div>
          <button className="icon-button signout-button" type="button" aria-label="Sign out" title="Sign out" onClick={onSignOut}>
            <SignOutIcon />
          </button>
        </div>
      </aside>
    </>
  );
}

function CloseIcon() {
  return <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18" /></svg>;
}

function SignOutIcon() {
  return <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 17l5-5-5-5M15 12H3m9-8h7a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-7" /></svg>;
}
