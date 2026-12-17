import { type FormEvent, type KeyboardEvent, type RefObject, useState } from "react";
import { SendIcon } from "./icons";

type Props = {
  inputRef: RefObject<HTMLTextAreaElement | null>;
  onSend: (message: string) => void;
};

export function Composer({ inputRef, onSend }: Props) {
  const [text, setText] = useState("");
  const canSend = text.trim() !== "";

  function submit(event: FormEvent) {
    event.preventDefault();
    if (!canSend) return;
    onSend(text.trim());
    setText("");
    // Closes the on-screen keyboard, which would cover the answer.
    if (window.matchMedia("(pointer: coarse)").matches) inputRef.current?.blur();
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    // While typing Chinese, Enter confirms a word and must not send. Safari reports that as keyCode 229.
    const composing = event.nativeEvent.isComposing || event.keyCode === 229;
    if (event.key === "Enter" && !event.shiftKey && !composing) submit(event);
  }

  return (
    <form onSubmit={submit} className="flex items-end gap-2 px-4 pt-3 pb-2">
      <label htmlFor="message" className="sr-only">
        Your message
      </label>
      {/* 16 px on touch screens: iOS zooms the page when a smaller input gets focus. */}
      <textarea
        id="message"
        ref={inputRef}
        rows={1}
        value={text}
        onChange={(event) => setText(event.target.value)}
        onKeyDown={handleKeyDown}
        placeholder="Degree, languages, experience"
        className="field-sizing-content max-h-32 min-h-11 min-w-0 flex-1 resize-none rounded-option border border-line bg-ground px-3 py-2.5 placeholder:text-ink-3 pointer-coarse:text-[16px]"
      />
      <button
        type="submit"
        aria-label="Send message"
        disabled={!canSend}
        className="grid size-11 shrink-0 place-items-center rounded-option bg-accent text-surface disabled:bg-line disabled:text-ink-3"
      >
        <SendIcon />
      </button>
    </form>
  );
}
