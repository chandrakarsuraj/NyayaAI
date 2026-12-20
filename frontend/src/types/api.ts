export interface HomeResponse {
  message: string;
  user: {
    uid: string;
    email: string | null;
  };
}

export interface ConversationMetadata {
  conversation_id: string;
  thread_id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ConversationListResponse {
  conversations: ConversationMetadata[];
  total: number;
  limit: number;
  offset: number;
}

export interface ConversationMessage {
  id: string | null;
  role: "human" | "ai";
  content: unknown;
  timestamp: string | null;
}

export interface ConversationHistory extends ConversationMetadata {
  messages: ConversationMessage[];
}

export interface ChatRequest {
  message: string;
  thread_id: string;
}

export interface ConversationMessageResponse {
  conversation_id: string;
  thread_id: string;
  assistant_response: ConversationMessage;
}
