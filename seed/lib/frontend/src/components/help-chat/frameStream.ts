/**
 * readTypedSseStream — like `readSseStream`, but keeps the `event:` name.
 *
 * The Bia frame vocabulary (CONTRACT §2) carries the frame TYPE in the SSE
 * `event:` line and only the fields in `data:`; `readSseStream` (which the
 * legacy help chat uses) drops the `event:` line. Same wire rules: frames end
 * at a blank line, `: ping` comments and unknown lines are ignored, a frame
 * whose `data` is not JSON is dropped, abort throws an `AbortError`.
 */
export interface TypedSseFrame {
  event: string;
  data: unknown;
}

export interface ReadTypedSseOptions {
  signal?: AbortSignal;
}

function abortError(): Error {
  const err = new Error("The operation was aborted.");
  err.name = "AbortError";
  return err;
}

function parseFrame(raw: string): TypedSseFrame | undefined {
  let event = "message";
  const dataLines: string[] = [];
  for (const rawLine of raw.split("\n")) {
    const line = rawLine.replace(/\r$/, "");
    if (line.startsWith(":")) continue; // comment / keep-alive ping
    if (line.startsWith("event:")) event = line.slice(6).trim();
    else if (line.startsWith("data:")) dataLines.push(line.slice(5).replace(/^ /, ""));
  }
  if (dataLines.length === 0) return undefined;
  try {
    return { event, data: JSON.parse(dataLines.join("\n")) };
  } catch {
    return undefined;
  }
}

export async function* readTypedSseStream(
  response: Response,
  options: ReadTypedSseOptions = {},
): AsyncGenerator<TypedSseFrame, void, undefined> {
  const { signal } = options;
  const reader = response.body?.getReader();
  if (!reader) throw new Error("Streaming não é suportado neste navegador.");
  const decoder = new TextDecoder();
  let buffer = "";

  const onAbort = () => {
    void reader.cancel().catch(() => undefined);
  };
  if (signal?.aborted) {
    onAbort();
    throw abortError();
  }
  signal?.addEventListener("abort", onAbort, { once: true });

  try {
    while (true) {
      const { done, value } = await reader.read();
      if (signal?.aborted) throw abortError();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const frames = buffer.replace(/\r\n/g, "\n").split("\n\n");
      buffer = frames.pop() ?? "";
      for (const frame of frames) {
        const parsed = parseFrame(frame);
        if (parsed) yield parsed;
      }
    }
    buffer += decoder.decode();
    const resto = parseFrame(buffer.replace(/\r\n/g, "\n"));
    if (resto) yield resto;
  } finally {
    signal?.removeEventListener("abort", onAbort);
  }
}
