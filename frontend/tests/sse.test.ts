import assert from "node:assert/strict";
import test from "node:test";
import { consumeSseStream } from "../src/services/sse.ts";

function streamOf(...chunks: string[]): ReadableStream<Uint8Array> {
  const encoder = new TextEncoder();
  return new ReadableStream<Uint8Array>({
    start(controller) {
      for (const chunk of chunks) controller.enqueue(encoder.encode(chunk));
      controller.close();
    },
  });
}

test("parses events split across arbitrary network chunks and CRLF boundaries", async () => {
  const received: string[] = [];
  await consumeSseStream(
    streamOf("data: Hel", "lo\r", "\n\r", "\ndata: next\n\n"),
    (data) => received.push(data),
  );
  assert.deepEqual(received, ["Hello", "next"]);
});

test("joins multiple data fields with newline and ignores comments", async () => {
  const received: string[] = [];
  await consumeSseStream(
    streamOf(": keepalive\ndata: first\ndata: second\n\n"),
    (data) => received.push(data),
  );
  assert.deepEqual(received, ["first\nsecond"]);
});

test("surfaces backend event:error payloads", async () => {
  await assert.rejects(
    consumeSseStream(streamOf("event: error\ndata: Chat request failed\n\n"), () => undefined),
    /Chat request failed/,
  );
});
