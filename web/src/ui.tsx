import { useCallback, useEffect, useState, type FormEvent, type ReactNode } from "react";
import { ApiError, get } from "./api";

/** Loads something, and again every few seconds if asked. */
export function useLoad<T>(path: string, everySeconds = 0) {
  const [data, setData] = useState<T>();
  const [error, setError] = useState("");
  const reload = useCallback(async () => {
    try {
      setData(await get<T>(path));
      setError("");
    } catch (problem) {
      setError((problem as Error).message);
      if (problem instanceof ApiError && problem.status === 401) location.reload();
    }
  }, [path]);
  useEffect(() => {
    void reload();
    if (!everySeconds) return;
    const timer = setInterval(reload, everySeconds * 1000);
    return () => clearInterval(timer);
  }, [reload, everySeconds]);
  return { data, error, reload };
}

/** Runs one action at a time and keeps any error message. */
export function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError>();
  const run = async (action: () => Promise<unknown>) => {
    if (busy) return;
    setBusy(true);
    setError(undefined);
    try {
      await action();
    } catch (problem) {
      setError(problem as ApiError);
    } finally {
      setBusy(false);
    }
  };
  return { busy, error, run, clear: () => setError(undefined) };
}

export const Problem = ({ children }: { children?: ReactNode }) =>
  children ? (
    <p className="problem" role="alert">
      ✋ {children}
    </p>
  ) : null;

export function Form({
  onSend,
  button,
  children,
}: {
  onSend: (values: Record<string, string>) => Promise<unknown>;
  button: string;
  children: ReactNode;
}) {
  const { busy, error, run } = useAction();
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    const values = Object.fromEntries(new FormData(form)) as Record<string, string>;
    void run(async () => {
      await onSend(values);
      form.reset();
    });
  };
  return (
    <form onSubmit={submit}>
      {children}
      <Problem>{error?.message}</Problem>
      <button disabled={busy}>{button}</button>
    </form>
  );
}

export function Field({ label, ...input }: { label: string } & React.ComponentProps<"input">) {
  return (
    <label>
      {label}
      <input required {...input} />
    </label>
  );
}

export function PrivateLink({ link, note, copy, copied }: { link: string; note: string; copy: string; copied: string }) {
  const [done, setDone] = useState(false);
  return (
    <div className="good" role="status">
      <p>{note}</p>
      <input readOnly value={link} aria-label={note} onFocus={(event) => event.target.select()} />
      <button
        type="button"
        className="quiet"
        onClick={() => void navigator.clipboard.writeText(link).then(() => setDone(true))}
      >
        {done ? copied : copy}
      </button>
    </div>
  );
}
