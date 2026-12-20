import { useState, type FormEvent, type KeyboardEvent } from "react";

interface ChatComposerProps {
  disabled: boolean;
  streaming: boolean;
  onSend: (text: string) => void;
  onCancel: () => void;
}

export default function ChatComposer({ disabled, streaming, onSend, onCancel }: ChatComposerProps) {
  const [value, setValue] = useState("");

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const message = value.trim();
    if (!message || disabled || streaming) return;
    onSend(message);
    setValue("");
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      event.currentTarget.form?.requestSubmit();
    }
  }

  return (
    <div className="composer-wrap">
      <form className="chat-composer" onSubmit={submit}>
        <textarea
          value={value}
          onChange={(event) => setValue(event.target.value)}
          onKeyDown={onKeyDown}
          placeholder="Ask a legal research question…"
          aria-label="Message NyayaAI"
          rows={1}
          disabled={disabled || streaming}
        />
        {streaming ? (
          <button className="cancel-button" type="button" onClick={onCancel} aria-label="Stop response">
            <span className="stop-square" aria-hidden="true" />
            Stop
          </button>
        ) : (
          <button className="send-button" type="submit" disabled={disabled || !value.trim()} aria-label="Send message">
            <SendIcon />
          </button>
        )}
      </form>
      <p className="composer-caption">NyayaAI can make mistakes. Verify important legal information with source material.</p>
    </div>
  );
}

function SendIcon() {
  return <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m4 12 16-8-5 16-3-7-8-1Zm8 1 8-9" /></svg>;
}
