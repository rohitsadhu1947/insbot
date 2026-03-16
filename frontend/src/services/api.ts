const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

export async function streamChat(
  message: string,
  conversationId: string,
  onToken: (text: string) => void,
  onSources: (sources: { product: string; section: string; page: number }[]) => void,
  onFollowups: (followups: string[]) => void,
  onDone: (conversationId: string) => void,
  onError: (error: string) => void
) {
  const url = `${API_URL}/chat/stream?message=${encodeURIComponent(message)}&conversation_id=${encodeURIComponent(conversationId)}`;

  try {
    const response = await fetch(url);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);

    const reader = response.body?.getReader();
    if (!reader) throw new Error("No response body");

    const decoder = new TextDecoder();
    let buffer = "";
    let currentConvId = conversationId;

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop() || "";

      let eventType = "";
      for (const line of lines) {
        if (line.startsWith("event: ")) {
          eventType = line.slice(7);
        } else if (line.startsWith("data: ")) {
          const data = JSON.parse(line.slice(6));

          switch (eventType) {
            case "init":
              currentConvId = data.conversation_id;
              break;
            case "token":
              onToken(data.text);
              break;
            case "sources":
              onSources(data.sources);
              break;
            case "followups":
              onFollowups(data.followups || []);
              break;
            case "override":
              // Response was overridden by guardrails
              onToken(data.text);
              break;
            case "error":
              onError(data.message);
              break;
            case "done":
              onDone(currentConvId);
              break;
          }
          eventType = "";
        }
      }
    }
  } catch (err) {
    onError(err instanceof Error ? err.message : "Connection failed");
  }
}

export async function getProducts() {
  const res = await fetch(`${API_URL}/products`);
  return res.json();
}

export async function healthCheck() {
  const res = await fetch(`${API_URL}/health`);
  return res.json();
}
