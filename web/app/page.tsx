"use client";

import { useReducer, useRef } from "react";
import { Composer } from "@/components/Composer";
import { Disclaimer } from "@/components/Disclaimer";
import { Header } from "@/components/Header";
import { MessageList } from "@/components/MessageList";
import { streamChat } from "@/lib/api";
import { chatReducer, initialState } from "@/lib/chat-reducer";
import type { ChatRequest } from "@/lib/types";

export default function Page() {
  const [state, dispatch] = useReducer(chatReducer, initialState);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const busy = state.turns.some((turn) => turn.status === "streaming");

  async function run(request: ChatRequest) {
    try {
      for await (const event of streamChat(request)) dispatch({ type: "event", event });
    } catch (error) {
      console.warn("Chat stream failed", error);
      dispatch({ type: "fail" });
    }
  }

  function start(request: ChatRequest) {
    if (busy) return;
    dispatch({ type: "start", request });
    void run(request);
  }

  function retry() {
    if (busy || !state.request) return;
    dispatch({ type: "retry" });
    void run(state.request);
  }

  return (
    <div className="grid h-dvh place-items-center">
      <main className="flex size-full max-w-[430px] flex-col overflow-hidden bg-ground min-[480px]:h-[min(880px,calc(100dvh-48px))] min-[480px]:rounded-[40px] min-[480px]:border min-[480px]:border-line min-[480px]:shadow-[0_24px_64px_rgb(17_24_39/0.14)]">
        <Header />
        <MessageList
          state={state}
          busy={busy}
          onSend={(message) => start({ kind: "message", message })}
          onPick={(pickerId, institutionId) => start({ kind: "pick", pickerId, institutionId })}
          onRetry={retry}
          onTypeName={() => inputRef.current?.focus()}
        />
        <div className="border-t border-line bg-surface">
          <Composer
            inputRef={inputRef}
            busy={busy}
            onSend={(message) => start({ kind: "message", message })}
          />
          <Disclaimer />
        </div>
      </main>
    </div>
  );
}
