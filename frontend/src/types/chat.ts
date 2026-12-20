import type { ConversationMessage } from "./api";

export interface ChatMessageView {
  id: string;
  role: "user" | "assistant";
  content: unknown;
}

export function toChatMessages(messages: ConversationMessage[]): ChatMessageView[] {
  return messages.flatMap((message) => {
    if (message.role !== "human" && message.role !== "ai") return [];
    return [
      {
        id: message.id ? `server-${message.id}` : crypto.randomUUID(),
        role: message.role === "human" ? "user" : "assistant",
        content: message.content,
      },
    ];
  });
}
