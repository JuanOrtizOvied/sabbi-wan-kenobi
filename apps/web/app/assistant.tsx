"use client";

import { AssistantRuntimeProvider } from "@assistant-ui/react";
import { useLangGraphRuntime } from "@assistant-ui/react-langgraph";
import { createClient } from "@/lib/chatApi";
import { Thread } from "@/components/assistant-ui/thread";

const client = createClient();

export function MyAssistant() {
  const runtime = useLangGraphRuntime({ client, graphId: "agent" });
  return (
    <AssistantRuntimeProvider runtime={runtime}>
      <Thread />
    </AssistantRuntimeProvider>
  );
}
