import { type ReactNode, useEffect, useRef, useState } from "react";

export function ScrollTable({ label, children }: { label: string; children: ReactNode }) {
  const region = useRef<HTMLElement>(null);
  const [overflow, setOverflow] = useState(false);
  useEffect(() => {
    const node = region.current;
    if (!node) return;
    const observer = new ResizeObserver(() => setOverflow(node.scrollWidth > node.clientWidth));
    observer.observe(node);
    if (node.firstElementChild) observer.observe(node.firstElementChild);
    return () => observer.disconnect();
  }, []);
  return (
    <section className="scroll" aria-label={label} ref={region} tabIndex={overflow ? 0 : undefined}>
      <table>{children}</table>
    </section>
  );
}
