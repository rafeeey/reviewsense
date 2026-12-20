import "@fontsource-variable/plus-jakarta-sans/index.css";
import "./style.css";
import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  ArrowRight,
  ChartNoAxesCombined,
  ChevronRight,
  FileChartColumn,
  Files,
  LayoutDashboard,
  Menu,
  MessageSquareText,
  Moon,
  ShieldCheck,
  Sun,
  Upload,
  X,
} from "lucide-react";
import { Button } from "./components/ui/button";
import { Analyzer, BatchView, Reports, type Active } from "./Analysis";
import { Insights, Performance, Distribution } from "./Insights";

const navigation = [
  { path: "/", name: "Ikhtisar", icon: LayoutDashboard },
  { path: "/ulasan", name: "Analisis ulasan", icon: MessageSquareText },
  { path: "/batch", name: "Analisis CSV", icon: Files },
  { path: "/wawasan", name: "Wawasan", icon: ChartNoAxesCombined },
  { path: "/laporan", name: "Laporan", icon: FileChartColumn },
  { path: "/model", name: "Kinerja model", icon: Activity },
];
const route = () => navigation.find((item) => item.path === location.hash.slice(1)) ?? navigation[0];

function Overview({ active, example }: { active?: Active; example: (text: string) => void }) {
  return (
    <>
      <section className="hero">
        <div>
          <h1>Apa kata pengguna?</h1>
          <p>Kenali sentimen dan temukan pola dalam ulasan aplikasi telemedisin berbahasa Indonesia.</p>
          <div className="actions">
            <a className="primary action" href="#/ulasan">
              <MessageSquareText />
              Analisis ulasan
            </a>
            <a className="outline-btn action" href="#/batch">
              <Upload />
              Unggah CSV
            </a>
          </div>
        </div>
        <img src="/voices.svg" alt="" />
      </section>
      {active ? (
        <>
          <div className="section-title">
            <h2>Ringkasan analisis</h2>
            <a href="#/wawasan">
              Lihat wawasan <ArrowRight />
            </a>
          </div>
          <Distribution batch={active.batch} />
        </>
      ) : (
        <>
          <div className="section-title">
            <h2>Coba dengan contoh</h2>
          </div>
          <p className="muted">Pilih ulasan sintetis untuk membukanya di halaman analisis.</p>
          <div className="examples">
            {[
              ["Konsultasi", "Dokter ramah dan penjelasannya sangat membantu."],
              ["Akses aplikasi", "Tidak bisa login setelah update."],
              ["Pengalaman pengguna", "Dokternya ramah tapi aplikasi sering error."],
            ].map(([topic, text]) => (
              <button type="button" className="example" key={topic} onClick={() => example(text)}>
                <span>
                  {topic}
                  <ArrowRight />
                </span>
                <q>{text}</q>
              </button>
            ))}
          </div>
        </>
      )}
      <div className="privacy">
        <ShieldCheck />
        <div>
          <strong>Privasi ulasan</strong>
          <p>
            Hapus nama, nomor kontak, dan informasi medis sebelum menganalisis. Hasil di halaman ini akan
            hilang saat dimuat ulang.
          </p>
        </div>
      </div>
    </>
  );
}

function App() {
  const [view, setView] = useState(route);
  const [dark, setDark] = useState(false);
  const [menu, setMenu] = useState(false);
  const [active, setActive] = useState<Active>();
  const [draft, setDraft] = useState("");
  const [ready, setReady] = useState<boolean>();
  const main = useRef<HTMLElement>(null);
  const opener = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    function navigate() {
      setView(route());
      setMenu(false);
      window.scrollTo(0, 0);
      main.current?.focus();
    }
    window.addEventListener("hashchange", navigate);
    return () => window.removeEventListener("hashchange", navigate);
  }, []);
  useEffect(() => {
    document.title = `${view.name} · ReviewSense`;
    const controller = new AbortController();
    fetch("/health", { signal: controller.signal })
      .then(async (r) => setReady(r.ok && (await r.json()).status === "ready"))
      .catch(() => {
        if (!controller.signal.aborted) setReady(false);
      });
    return () => controller.abort();
  }, [view]);
  useEffect(() => {
    const close = (e: KeyboardEvent) => {
      if (e.key === "Escape" && menu) {
        setMenu(false);
        opener.current?.focus();
      }
    };
    document.addEventListener("keydown", close);
    return () => document.removeEventListener("keydown", close);
  }, [menu]);
  return (
    <div className={dark ? "app dark" : "app"}>
      <button type="button" className="skip" onClick={() => main.current?.focus()}>
        Lewati navigasi
      </button>
      <aside>
        <div className="brandline">
          <a className="brand" href="#/">
            <img src="/mark.svg" alt="" />
            ReviewSense
          </a>
          <Button
            ref={opener}
            className="menu"
            size="icon"
            variant="ghost"
            aria-expanded={menu}
            aria-controls="nav"
            aria-label="Menu"
            onClick={() => setMenu(!menu)}
          >
            {menu ? <X /> : <Menu />}
          </Button>
        </div>
        <nav id="nav" className={menu ? "open" : ""} aria-label="Menu utama">
          {navigation.map(({ path, icon: Icon, name }) => (
            <a
              key={path}
              href={`#${path}`}
              aria-current={view.path === path ? "page" : undefined}
              onClick={() => setMenu(false)}
            >
              <Icon />
              {name}
            </a>
          ))}
        </nav>
        <div className="aside-end">
          <span>ReviewSense</span>
          <span>v1.1 RC</span>
        </div>
      </aside>
      <div className="workspace">
        <header>
          <div className="crumb">
            <span>Ruang kerja</span>
            <ChevronRight />
            {view.name}
          </div>
          <span className="health" role="status">
            <i className={ready ? "online" : ""} />
            {ready === undefined ? "Memeriksa model" : ready ? "Model siap" : "Model tidak tersedia"}
          </span>
          <Button
            variant="ghost"
            size="icon"
            aria-label={dark ? "Mode terang" : "Mode gelap"}
            onClick={() => setDark(!dark)}
          >
            {dark ? <Sun /> : <Moon />}
          </Button>
        </header>
        <main id="content" tabIndex={-1} ref={main}>
          {view.path !== "/" && <h1>{view.name}</h1>}
          {view.path === "/" && (
            <Overview
              active={active}
              example={(text) => {
                setDraft(text);
                location.hash = "/ulasan";
              }}
            />
          )}
          {view.path === "/ulasan" && <Analyzer text={draft} setText={setDraft} />}
          {view.path === "/batch" && <BatchView active={active} setActive={setActive} />}
          {view.path === "/wawasan" && <Insights active={active} />}
          {view.path === "/laporan" && <Reports active={active} setActive={setActive} />}
          {view.path === "/model" && <Performance />}
        </main>
      </div>
    </div>
  );
}

createRoot(document.getElementById("root") as HTMLElement).render(<App />);
