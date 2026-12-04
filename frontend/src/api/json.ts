import { isInteger, LosslessNumber, parse, stringify } from "lossless-json";

// Generated sampling seeds can be 64-bit integers. Keep their exact decimal value
// in read-only snapshots; ordinary bounded counts and parameters remain numbers.
export function parseResponse(text: string): unknown {
  return parse(text, undefined, {
    parseNumber: (value) =>
      isInteger(value) && !Number.isSafeInteger(Number(value))
        ? new LosslessNumber(value)
        : Number(value),
  });
}
export function formatJSON(value: unknown): string {
  return stringify(value, undefined, 2) ?? "null";
}
