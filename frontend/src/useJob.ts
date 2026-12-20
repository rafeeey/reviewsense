import { useEffect, useRef, useState } from "react";
import { Problem } from "./api";

export function useJob() {
  const active = useRef<AbortController | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => () => active.current?.abort(), []);
  function cancel(message = "") {
    active.current?.abort();
    active.current = null;
    setBusy(false);
    setError(message);
  }
  async function run<T>(
    task: (signal: AbortSignal) => Promise<T>,
    success: (value: T) => void,
    mismatch?: () => void,
  ) {
    cancel();
    const current = new AbortController();
    active.current = current;
    setBusy(true);
    const timer = setTimeout(() => {
      if (active.current === current) cancel("Waktu tunggu habis. Coba lagi.");
    }, 60000);
    try {
      const value = await task(current.signal);
      if (!current.signal.aborted) success(value);
    } catch (e) {
      if (current.signal.aborted) return;
      if (e instanceof Problem && e.status === 409) mismatch?.();
      setError(
        e instanceof Problem ? e.message : "Layanan tidak tersedia. Periksa koneksi dan coba lagi.",
      );
    } finally {
      clearTimeout(timer);
      if (active.current === current) {
        active.current = null;
        setBusy(false);
      }
    }
  }
  return { busy, error, run, cancel };
}
