"use client";

import { AssistantRuntimeProvider } from "@assistant-ui/react";
import {
  useLangGraphRuntime,
  unstable_createLangGraphStream,
} from "@assistant-ui/react-langgraph";
import { createClient } from "@/lib/chatApi";
import { Thread } from "@/components/assistant-ui/thread";

const client = createClient();
const stream = unstable_createLangGraphStream({ client, assistantId: "agent" });

export function MyAssistant() {
  const runtime = useLangGraphRuntime({ stream });
  return (
    <AssistantRuntimeProvider runtime={runtime}>
      <Thread />
    </AssistantRuntimeProvider>
  );
}
