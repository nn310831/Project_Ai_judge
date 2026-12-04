import {
  createContext,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import { ApiClient } from "../api/client";
import { isUUID, type Judge } from "../api/types";

interface Preferences {
  model: string;
  gpt: string;
  claude: string;
  gemini: string;
}
const empty = { model: "", gpt: "", claude: "", gemini: "" };
function readPreferences(): Preferences {
  try {
    const value = JSON.parse(
      localStorage.getItem("ai-judge-preferences-v1") || "{}",
    );
    return Object.fromEntries(
      Object.keys(empty).map((key) => [
        key,
        typeof value[key] === "string" && isUUID(value[key]) ? value[key] : "",
      ]),
    ) as unknown as Preferences;
  } catch {
    return empty;
  }
}
const Session = createContext<{
  api: ApiClient;
  connected: boolean;
  desktop: boolean;
  connect: (token: string) => void;
  disconnect: () => void;
  preferences: Preferences;
  select: (key: "model" | Judge, id: string) => void;
} | null>(null);
export function SessionProvider({
  children,
  desktop = false,
}: {
  children: ReactNode;
  desktop?: boolean;
}) {
  const [token, setToken] = useState("");
  const [preferences, setPreferences] = useState(readPreferences);
  const api = useMemo(() => new ApiClient(token, desktop), [token, desktop]);
  return (
    <Session.Provider
      value={{
        api,
        connected: desktop || !!token,
        desktop,
        connect: setToken,
        disconnect: () => setToken(""),
        preferences,
        select: (key, id) =>
          setPreferences((old) => {
            const value = { ...old, [key]: id };
            try {
              localStorage.setItem(
                "ai-judge-preferences-v1",
                JSON.stringify(value),
              );
            } catch {
              /* Selection still works in memory. */
            }
            return value;
          }),
      }}
    >
      {children}
    </Session.Provider>
  );
}
export function useSession() {
  const context = useContext(Session);
  if (!context) throw new Error("Session required");
  return context;
}
