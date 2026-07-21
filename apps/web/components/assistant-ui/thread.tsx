"use client";

import { type FC } from "react";
import {
  ActionBarPrimitive,
  ComposerPrimitive,
  ErrorPrimitive,
  MessagePrimitive,
  ThreadPrimitive,
} from "@assistant-ui/react";
import { MarkdownTextPrimitive } from "@assistant-ui/react-markdown";
import remarkGfm from "remark-gfm";

/**
 * Default assistant-ui Thread component. Minimal, domain-free chat UI wired
 * to whatever runtime `assistant.tsx` provides via `AssistantRuntimeProvider`.
 */
export const Thread: FC = () => {
  return (
    <ThreadPrimitive.Root className="flex h-full min-h-0 flex-col bg-background">
      <ThreadPrimitive.Viewport
        autoScroll
        className="flex flex-1 flex-col gap-4 overflow-y-auto overflow-x-hidden px-4 py-6"
      >
        <ThreadPrimitive.If empty>
          <WelcomeMessage />
        </ThreadPrimitive.If>

        <ThreadPrimitive.Messages>
          {({ message }) => {
            if (message.role === "user") return <UserMessage />;
            if (message.role === "assistant") return <AssistantMessage />;
            return null;
          }}
        </ThreadPrimitive.Messages>
      </ThreadPrimitive.Viewport>

      <div className="shrink-0 border-t border-foreground/10 px-4 py-4">
        <Composer />
      </div>
    </ThreadPrimitive.Root>
  );
};

const WelcomeMessage: FC = () => (
  <div className="m-auto flex max-w-sm flex-col items-center gap-2 text-center">
    <p className="text-base font-semibold text-foreground">
      How can I help you today?
    </p>
    <p className="text-sm text-foreground/60">
      Ask a question to start the conversation.
    </p>
  </div>
);

const MarkdownText: FC = () => (
  <MarkdownTextPrimitive
    className="assistant-markdown"
    remarkPlugins={[remarkGfm]}
  />
);

const UserMessage: FC = () => (
  <MessagePrimitive.Root className="ml-auto flex max-w-[85%] flex-col items-end gap-1">
    <div className="rounded-[18px_18px_4px_18px] bg-foreground px-4 py-2.5 text-background">
      <MessagePrimitive.Content />
    </div>
  </MessagePrimitive.Root>
);

const AssistantMessage: FC = () => (
  <MessagePrimitive.Root className="mr-auto flex w-full min-w-0 max-w-full flex-col items-start gap-1">
    <div className="min-w-0 max-w-full text-foreground">
      <MessagePrimitive.Content components={{ Text: MarkdownText }} />
      <MessagePrimitive.Error>
        <ErrorPrimitive.Root className="mt-2 flex flex-col gap-2 rounded-md border border-red-400 bg-red-50 px-3 py-2 text-sm text-red-700">
          <ErrorPrimitive.Message />
        </ErrorPrimitive.Root>
      </MessagePrimitive.Error>
    </div>
    <ActionBarPrimitive.Root className="flex gap-2 text-xs text-foreground/60">
      <ActionBarPrimitive.Copy className="hover:text-foreground">
        Copy
      </ActionBarPrimitive.Copy>
      <ActionBarPrimitive.Reload className="hover:text-foreground">
        Retry
      </ActionBarPrimitive.Reload>
    </ActionBarPrimitive.Root>
  </MessagePrimitive.Root>
);

const SendIcon: FC = () => (
  <svg
    width="16"
    height="16"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth="2"
    strokeLinecap="round"
    strokeLinejoin="round"
  >
    <line x1="22" y1="2" x2="11" y2="13" />
    <polygon points="22 2 15 22 11 13 2 9 22 2" />
  </svg>
);

const Composer: FC = () => (
  <ComposerPrimitive.Root className="flex items-end gap-2 rounded-2xl border border-foreground/20 bg-background px-3 py-2">
    <ComposerPrimitive.Input
      placeholder="Send a message..."
      rows={1}
      className="max-h-40 min-h-9 flex-1 resize-none bg-transparent py-1.5 text-sm outline-none"
    />
    <ThreadPrimitive.If running={false}>
      <ComposerPrimitive.Send className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-foreground text-background transition-opacity hover:opacity-90 disabled:opacity-40">
        <SendIcon />
      </ComposerPrimitive.Send>
    </ThreadPrimitive.If>
    <ThreadPrimitive.If running>
      <ComposerPrimitive.Cancel className="rounded-lg border border-foreground/20 px-3 py-1.5 text-sm">
        Cancel
      </ComposerPrimitive.Cancel>
    </ThreadPrimitive.If>
  </ComposerPrimitive.Root>
);
