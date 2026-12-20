import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import type { ChatMessageView } from "../types/chat";

function messageText(content: unknown): string {
  if (typeof content === "string") return content;
  if (Array.isArray(content)) {
    return content
      .map((block) => {
        if (typeof block === "object" && block !== null && "text" in block && typeof block.text === "string") {
          return block.text;
        }
        return "";
      })
      .filter(Boolean)
      .join("\n");
  }
  if (content == null) return "";
  if (typeof content === "object") {
    try {
      return JSON.stringify(content, null, 2);
    } catch {
      return String(content);
    }
  }
  return String(content);
}

export default function ChatMessage({ message }: { message: ChatMessageView }) {
  const assistant = message.role === "assistant";
  const text = messageText(message.content);

  return (
    <article className={`message-row ${assistant ? "message-assistant" : "message-user"}`}>
      <div className={`message-avatar ${assistant ? "assistant-avatar" : "user-message-avatar"}`} aria-hidden="true">
        {assistant ? "⚖" : "You"}
      </div>
      <div className="message-body">
        <div className="message-label">{assistant ? "NyayaAI" : "You"}</div>
        {assistant ? (
          text ? (
            <div className="markdown-content">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{text}</ReactMarkdown>
            </div>
          ) : (
            <div className="typing-indicator" aria-label="NyayaAI is responding">
              <span /><span /><span />
            </div>
          )
        ) : (
          <div className="user-message-content">{text}</div>
        )}
      </div>
    </article>
  );
}
