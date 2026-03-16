export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: SourceReference[];
  followups?: string[];
  timestamp: Date;
}

export interface SourceReference {
  product: string;
  section: string;
  page: number;
  company?: string;
}
