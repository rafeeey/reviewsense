import { ScrollTable } from "./ScrollTable";
import { ArrowRight, Download, FileSpreadsheet, Upload } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { type Batch, type Detail, labels, names, request, type Outcome } from "./api";
import { Button } from "./components/ui/button";
import { useJob } from "./useJob";

export type Active = { file: File; batch: Batch };
type Props = { active?: Active; setActive: (active?: Active) => void };
const number = (x: number, digits = 2) =>
  x.toLocaleString("id-ID", { minimumFractionDigits: digits, maximumFractionDigits: digits });
export const percent = (n: number) => `${number(n * 100)}%`;
export const signed = (n: number, digits = 4) => (n > 0 ? "+" : "") + number(n, digits);
export function Label({ value }: { value: Outcome }) {
  return <span className={`tag ${value}`}>{names[value]}</span>;
}
function Notice({ job }: { job: ReturnType<typeof useJob> }) {
  return (
    <>
      {job.error && (
        <p className="error" role="alert">
          {job.error}
        </p>
      )}
      {job.busy && (
        <div className="actions">
          <span role="status">Sedang memproses…</span>
          <Button variant="ghost" onClick={() => job.cancel("Permintaan dibatalkan.")}>
            Batalkan
          </Button>
        </div>
      )}
    </>
  );
}
export function Analyzer({ text, setText }: { text: string; setText: (text: string) => void }) {
  const [detail, setDetail] = useState<Detail>();
  const job = useJob();
  const length = [...text].length;
  function edit(value: string) {
    job.cancel();
    setDetail(undefined);
    setText(value);
  }
  const result = detail?.result;
  const scores = result?.scores;
  const explanation = detail?.explanation;
  const max = Math.max(...(explanation?.contributions.map((c) => Math.abs(c.contribution)) ?? []));
  return (
    <>
      <p className="intro">Periksa prediksi sentimen dan kata yang memengaruhi skor model.</p>
      <section className="panel">
        <label htmlFor="review">Teks ulasan</label>
        <textarea
          id="review"
          autoComplete="off"
          spellCheck={false}
          rows={4}
          placeholder="Tulis atau tempel satu ulasan di sini…"
          value={text}
          onChange={(e) => edit(e.target.value)}
        />
        <div className="between">
          <span className="muted">Hindari data pribadi.</span>
          <span className={length > 5000 ? "error" : "muted"}>
            {length.toLocaleString("id-ID")} / 5.000
          </span>
        </div>
        <div className="actions">
          <Button
            disabled={job.busy || !text.trim() || length > 5000}
            onClick={() => job.run((signal) => request<Detail>("explain", signal, text), setDetail)}
          >
            Analisis ulasan <ArrowRight />
          </Button>
          <Button variant="ghost" onClick={() => edit("")}>
            Bersihkan
          </Button>
        </div>
        <Notice job={job} />
      </section>
      {result && (
        <section className="panel">
          <div className="between" role="status">
            <h2>Prediksi sentimen</h2>
            <Label value={result.prediction} />
          </div>
          {scores ? (
            <>
              {labels.map((label) => {
                const score = scores[label];
                return (
                  <div className="score" key={label}>
                    <span>{names[label]}</span>
                    <div className="track">
                      <div className={label} style={{ width: percentWidth(score) }} />
                    </div>
                    <strong>{percent(score)}</strong>
                  </div>
                );
              })}
              {result.model_score !== null && result.model_score < 0.6 && (
                <p className="notice">
                  Skor rendah (di bawah 60%). Periksa konteks ulasan secara manual.
                </p>
              )}
              <p className="muted">
                Probabilitas model belum dikalibrasi. Prediksi bisa berbeda dari maksud pengguna.
              </p>
            </>
          ) : (
            <p>Kosakata ulasan tidak dikenali model. Skor dan penjelasan tidak tersedia.</p>
          )}
        </section>
      )}
      {explanation && (
        <section className="panel">
          <h2>Kontribusi kata</h2>
          <p>
            Nilai positif menaikkan skor keputusan untuk kelas terpilih, nilai negatif menurunkannya.
            Skor ini berbeda dari probabilitas dan tidak menunjukkan sebab-akibat.
          </p>
          {explanation.contributions.length > 0 && (
            <ScrollTable label="Kontribusi istilah">
              <thead>
                <tr>
                  <th>Istilah</th>
                  <th>Pengaruh</th>
                  <th>Kontribusi</th>
                </tr>
              </thead>
              <tbody>
                {explanation.contributions.map(({ term, contribution }) => (
                  <tr key={term}>
                    <td>{term}</td>
                    <td>
                      <div className="axis">
                        <i
                          style={{ width: percentWidth(Math.abs(contribution) / (max || 1) / 2) }}
                          className={contribution < 0 ? "minus" : "plus"}
                        />
                      </div>
                    </td>
                    <td>{signed(contribution)}</td>
                  </tr>
                ))}
              </tbody>
            </ScrollTable>
          )}
          <div className="stats">
            {[
              ["Intersep", explanation.intercept],
              ["Sisa kontribusi", explanation.remainder],
              ["Skor keputusan", explanation.decision_score],
            ].map(([label, value]) => (
              <div key={label}>
                {label}
                <strong>{signed(Number(value))}</strong>
              </div>
            ))}
          </div>
          {explanation.terms_withheld && (
            <p className="muted">
              Sebagian istilah disembunyikan untuk privasi atau batas tampilan. Nilainya termasuk dalam
              sisa kontribusi.
            </p>
          )}
        </section>
      )}
    </>
  );
}
function percentWidth(n: number) {
  return `${100 * n}%`;
}

export function Empty() {
  return (
    <section className="panel">
      <h2>Belum ada analisis CSV</h2>
      <p>Unggah berkas dan jalankan analisis untuk melihat hasil di sini.</p>
      <a className="primary action" href="#/batch">
        <Upload />
        Unggah CSV
      </a>
    </section>
  );
}

function download(active: Active, format: "csv" | "xlsx", signal: AbortSignal) {
  return request<void>(
    format === "csv" ? "analyze/batch" : "reports/excel",
    signal,
    active.file,
    format,
    active.batch.model_sha256,
  );
}

export function BatchView({ active, setActive }: Props) {
  const [file, setFile] = useState(active?.file);
  const [preview, setPreview] = useState("");
  const [page, setPage] = useState(0);
  const input = useRef<HTMLInputElement>(null);
  const job = useJob();
  const batch = active?.batch;
  useEffect(() => {
    let current = true;
    if (file)
      file
        .slice(0, 600)
        .text()
        .then((value) => {
          if (current) setPreview(value);
        })
        .catch(() => {
          if (current) setPreview("Pratinjau tidak tersedia.");
        });
    return () => {
      current = false;
    };
  }, [file]);
  function choose(next?: File) {
    job.cancel();
    setActive();
    setFile(undefined);
    setPreview("");
    setPage(0);
    if (input.current) input.current.value = "";
    if (!next) return;
    if (!next.name.toLowerCase().endsWith(".csv") || !next.size || next.size > 5242880) {
      job.cancel("Pilih berkas CSV yang berisi data, maksimal 5 MiB.");
      return;
    }
    setFile(next);
  }
  const start = page * 10;
  return (
    <>
      <p className="intro">
        Analisis hingga 5.000 ulasan sekaligus. Hapus informasi pribadi sebelum mengunggah.
      </p>
      <section className="panel">
        <div className="upload">
          <FileSpreadsheet />
          <strong>{file?.name ?? "Pilih berkas CSV"}</strong>
          <p>UTF-8 · Maks. 5 MiB · Maks. 5.000 karakter per ulasan</p>
          <input
            ref={input}
            hidden
            id="file"
            type="file"
            accept=".csv,text/csv"
            aria-label="Berkas CSV"
            onChange={(e) => choose(e.target.files?.[0])}
          />
          <Button variant="outline" onClick={() => input.current?.click()}>
            <Upload />
            {file ? "Ganti berkas" : "Pilih CSV"}
          </Button>
        </div>
        <p>
          Gunakan satu kolom <code>review</code> dan maksimal 64 nama kolom unik. Setiap baris harus
          lengkap dan memuat huruf. Baris kosong akan ditolak.
        </p>
        {file && !batch && (
          <details>
            <summary>Pratinjau awal berkas</summary>
            <pre>{preview}</pre>
          </details>
        )}
        <div className="actions">
          {!batch && (
            <Button
              disabled={!file || job.busy}
              onClick={() =>
                file &&
                job.run(
                  (signal) => request<Batch>("analyze/batch", signal, file),
                  (batch) => setActive({ file, batch }),
                )
              }
            >
              Analisis CSV <ArrowRight />
            </Button>
          )}
          {batch && (
            <a className="primary action" href="#/wawasan">
              Lihat wawasan <ArrowRight />
            </a>
          )}
          {file && (
            <Button variant="ghost" onClick={() => choose()}>
              Hapus berkas
            </Button>
          )}
        </div>
        <Notice job={job} />
      </section>
      {batch && (
        <section className="panel">
          <div className="between">
            <h2>Hasil prediksi</h2>
            <Button
              variant="outline"
              disabled={job.busy}
              onClick={() =>
                job.run(
                  (signal) => download(active, "csv", signal),
                  () => {},
                  () => setActive(),
                )
              }
            >
              <Download />
              Unduh CSV
            </Button>
          </div>
          <p role="status">{batch.summary.summary}</p>
          <p className="muted">
            Skor belum dikalibrasi. Unduhan mengirim ulang berkas dan memuat teks ulasan.
          </p>
          <ScrollTable label="Hasil prediksi">
            <thead>
              <tr>
                <th>Baris</th>
                <th>Ulasan</th>
                <th>Prediksi</th>
                <th>Skor</th>
              </tr>
            </thead>
            <tbody>
              {batch.rows.slice(start, start + 10).map(({ row, review, result }) => (
                <tr key={row}>
                  <td>{row}</td>
                  <td className="review">{review}</td>
                  <td>
                    <Label value={result.prediction} />
                  </td>
                  <td>{result.model_score === null ? "—" : percent(result.model_score)}</td>
                </tr>
              ))}
            </tbody>
          </ScrollTable>
          <div className="between pagination">
            <span>
              {start + 1}–{Math.min(start + 10, batch.rows.length)} dari {batch.rows.length}
            </span>
            <div>
              <Button variant="ghost" disabled={!page} onClick={() => setPage(page - 1)}>
                Sebelumnya
              </Button>
              <Button
                variant="outline"
                disabled={start + 10 >= batch.rows.length}
                onClick={() => setPage(page + 1)}
              >
                Berikutnya
              </Button>
            </div>
          </div>
        </section>
      )}
    </>
  );
}

export function Reports({ active, setActive }: Props) {
  const job = useJob();
  const [done, setDone] = useState(false);
  return (
    <>
      <p className="intro">
        Simpan ringkasan, distribusi, kata kunci, prediksi, dan batasan model dalam satu buku kerja.
      </p>
      {active ? (
        <section className="panel">
          <h2>{active.file.name}</h2>
          <p>{active.batch.summary.total} ulasan · Excel (.xlsx)</p>
          <p className="notice">
            Berkas CSV dikirim ulang untuk membuat laporan. Lembar Predictions memuat teks asli ulasan
            yang mungkin berisi data pribadi. Bagikan dengan hati-hati.
          </p>
          <Button
            disabled={job.busy}
            onClick={() => {
              setDone(false);
              job.run(
                (signal) => download(active, "xlsx", signal),
                () => setDone(true),
                () => setActive(),
              );
            }}
          >
            <Download />
            Unduh Excel
          </Button>
          {done && <p role="status">Unduhan dimulai.</p>}
        </section>
      ) : (
        <Empty />
      )}
      <Notice job={job} />
    </>
  );
}
