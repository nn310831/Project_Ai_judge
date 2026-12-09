import { ApiError } from "./client";
import { useEffect, useRef, useState } from "react";

// One request at a time; cleanup cancels obsolete responses. Poll only after settlement.
export function useQuery<T>(
  key: string,
  loader: (signal: AbortSignal) => Promise<T>,
  poll?: (value: T) => boolean,
) {
  const loadRef = useRef(loader);
  loadRef.current = loader;
  const pollRef = useRef(poll);
  pollRef.current = poll;
  const [revision, refresh] = useState(0);
  const [state, setState] = useState<{
    key: string;
    data?: T;
    error?: unknown;
    loading: boolean;
    updated?: string;
  }>({ key, loading: true });
  useEffect(() => {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    let failures = 0;
    async function load() {
      setState((previous) =>
        previous.key === key
          ? { ...previous, loading: !previous.data }
          : { key, loading: true },
      );
      try {
        const data = await loadRef.current(controller.signal);
        if (controller.signal.aborted) return;
        failures = 0;
        setState({
          key,
          data,
          loading: false,
          updated: new Date().toISOString(),
        });
        if (pollRef.current?.(data)) timer = setTimeout(load, 3000);
      } catch (error) {
        if (controller.signal.aborted) return;
        setState((previous) => ({
          ...(previous.key === key ? previous : {}),
          key,
          loading: false,
          error,
        }));
        if (
          pollRef.current &&
          !(
            error instanceof ApiError &&
            [401, 403, 404, 422].includes(error.status)
          )
        )
          timer = setTimeout(load, Math.min(3000 * 2 ** ++failures, 30000));
      }
    }
    void load();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [key, revision]);
  return {
    ...(state.key === key
      ? state
      : {
          key,
          loading: true,
          data: undefined,
          error: undefined,
          updated: undefined,
        }),
    refresh: () => refresh((v) => v + 1),
  };
}
