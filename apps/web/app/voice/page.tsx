import { VoiceChat } from "./voice-chat";

/**
 * Server component entry for `/voice`. Route-level auth is already enforced
 * by `middleware.ts`'s default matcher (no `/voice`-specific change needed);
 * the premium-tier check itself happens client-side in `<VoiceChat />` via
 * `useAuth()`.
 */
export default function VoicePage() {
  return <VoiceChat />;
}
