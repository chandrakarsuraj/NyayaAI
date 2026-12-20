export async function consumeSseStream(
  stream: ReadableStream<Uint8Array>,
  onData: (data: string) => void,
): Promise<void> {
  const reader = stream.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let eventName = "message";
  let dataLines: string[] = [];

  const dispatchEvent = () => {
    if (dataLines.length > 0) {
      const data = dataLines.join("\n");
      if (eventName === "error") {
        throw new Error(data || "The chat API failed while generating a response.");
      }
      onData(data);
    }
    eventName = "message";
    dataLines = [];
  };

  const processLine = (line: string) => {
    if (line === "") {
      dispatchEvent();
      return;
    }
    if (line.startsWith(":")) return;

    const separator = line.indexOf(":");
    const field = separator < 0 ? line : line.slice(0, separator);
    let value = separator < 0 ? "" : line.slice(separator + 1);
    if (value.startsWith(" ")) value = value.slice(1);

    if (field === "data") dataLines.push(value);
    else if (field === "event") eventName = value;
  };

  const consumeLines = (final = false) => {
    while (buffer.length > 0) {
      const lineBreak = buffer.search(/[\r\n]/);
      if (lineBreak < 0) break;
      const separator = buffer[lineBreak];
      if (separator === "\r" && lineBreak === buffer.length - 1 && !final) break;

      const line = buffer.slice(0, lineBreak);
      const separatorLength =
        separator === "\r" && buffer[lineBreak + 1] === "\n" ? 2 : 1;
      buffer = buffer.slice(lineBreak + separatorLength);
      processLine(line);
    }

    if (final) {
      if (buffer.length > 0) processLine(buffer);
      buffer = "";
      dispatchEvent();
    }
  };

  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) {
        buffer += decoder.decode();
        consumeLines(true);
        break;
      }
      buffer += decoder.decode(value, { stream: true });
      consumeLines();
    }
  } catch (error) {
    try {
      await reader.cancel(error);
    } catch {
      // The stream may already have closed after the error event.
    }
    throw error;
  } finally {
    reader.releaseLock();
  }
}
