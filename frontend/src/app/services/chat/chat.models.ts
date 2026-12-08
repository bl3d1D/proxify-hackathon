import { AgentStatus } from '../path/path.models';

export interface CareerMessage {
  id: number;
  role: 'user' | 'assistant';
  content: string;
  source: 'user' | 'ai' | 'fallback';
  model: string;
  fallback_reason: string;
  created_at: string;
}

export interface CareerChatHistory {
  agent: AgentStatus;
  messages: CareerMessage[];
}

export interface CareerChatSend {
  message: string;
  simulate_failure?: boolean;
}

export interface CareerChatReply {
  user_message: CareerMessage;
  assistant_message: CareerMessage;
}
