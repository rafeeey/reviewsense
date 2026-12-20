import { ScrollTable } from "./ScrollTable";
import { useEffect, useEffectEvent, useState } from "react";
import { lazy, Suspense } from "react";
import { type Active, Empty, Label, percent, signed } from "./Analysis";
import { type Batch, labels, type Metrics, names, request } from "./api";
import { Button } from "./components/ui/button";
import { useJob } from "./useJob";

const Chart = lazy(() => import("./Chart"));

export function Distribution({ batch }: { batch: Batch }) {
  const { total, distribution, summary } = batch.summary;
  return (
    <section className="panel">
      <h2>Distribusi sentimen</h2>
      <p>{summary}</p>
      <div className="distribution">
        <div className="donut" aria-hidden="true">
          <Suspense fallback={null}>
            <Chart distribution={distribution} />
          </Suspense>
          <div>
            <strong>{total.toLocaleString("id-ID")}</strong>ulasan
          </div>
        </div>
        <ScrollTable label="Distribusi sentimen">
          <thead>
            <tr>
              <th>Prediksi</th>
              <th>Jumlah</th>
              <th>Persentase</th>
            </tr>
          </thead>
          <tbody>
            {distribution.map((row) => (
              <tr key={row.label}>
                <td>
                  <Label value={row.label} />
                </td>
                <td>{row.count}</td>
                <td>{percent(row.percentage / 100)}</td>
              </tr>
            ))}
          </tbody>
        </ScrollTable>
      </div>
      <p className="muted">
        Persentase dihitung dari semua ulasan, termasuk yang tidak dikenali. Angka ditampilkan dengan
        pembulatan.
      </p>
    </section>
  );
}

export function Insights({ active }: { active?: Active }) {
  if (!active) return <Empty />;
  const { batch } = active;
  return (
    <>
      <p className="intro">
        {active.file.name} · {batch.summary.total} ulasan
      </p>
      <Distribution batch={batch} />
      <section className="panel">
        <h2>Kata kunci menurut prediksi</h2>
        <p>
          Maksimal 10 frasa yang disetujui per kelompok. Dukungan menghitung ulasan yang memuat frasa.
          Ulasan yang tidak dikenali dikecualikan.
        </p>
        <p>
          Pembanding mencakup semua prediksi lain yang dikenali. Selisih negatif berarti frasa lebih
          jarang muncul di kelompok ini, nol berarti sama sering. Hubungan ini tidak membuktikan
          sebab-akibat.
        </p>
        {(["POSITIVE", "NEGATIVE"] as const).map((label) => (
          <div key={label}>
            <h3>{names[label]}</h3>
            {batch.keywords[label].length ? (
              <ScrollTable label={`Frasa ${names[label]}`}>
                <thead>
                  <tr>
                    <th>Frasa</th>
                    <th>Dukungan / grup</th>
                    <th>Prevalensi</th>
                    <th>Pembanding</th>
                    <th>Selisih (pp)</th>
                  </tr>
                </thead>
                <tbody>
                  {batch.keywords[label].map((t) => (
                    <tr key={t.phrase}>
                      <td>{t.phrase}</td>
                      <td>
                        {t.support} / {t.eligible}
                      </td>
                      <td>{percent(t.prevalence)}</td>
                      <td>
                        {t.comparator_prevalence === null ? "—" : percent(t.comparator_prevalence)}
                      </td>
                      <td>{t.contrast_pp === null ? "—" : signed(t.contrast_pp, 2)}</td>
                    </tr>
                  ))}
                </tbody>
              </ScrollTable>
            ) : (
              <p>Belum ada frasa yang disetujui dengan dukungan minimal tiga ulasan di kelompok ini.</p>
            )}
          </div>
        ))}
        <p className="muted">pp = poin persentase. Tanda — berarti tidak ada kelompok pembanding.</p>
      </section>
    </>
  );
}

export function Performance() {
  const [data, setData] = useState<Metrics>();
  const job = useJob();
  const load = () => job.run((signal) => request<Metrics>("model/metrics", signal), setData);
  const initialLoad = useEffectEvent(load);
  useEffect(() => {
    void initialLoad();
  }, []);
  return (
    <>
      <p className="intro">
        Evaluasi historis pada data uji telemedisin Indonesia, sebelum aturan kosakata tidak dikenali
        diterapkan. Hasil ini terpisah dari ulasan Anda.
      </p>
      {job.busy && <p role="status">Memuat evaluasi…</p>}
      {job.error && (
        <div role="alert">
          {job.error} <Button onClick={load}>Coba lagi</Button>
        </div>
      )}
      {data && (
        <>
          <section className="panel">
            <h2>Hasil pengujian</h2>
            <div className="stats">
              <div>
                <span>Macro-F1</span>
                <strong>{data.macro_f1.toFixed(4).replace(".", ",")}</strong>
              </div>
              <div>
                Akurasi<strong>{percent(data.accuracy)}</strong>
              </div>
              <div>
                F1 tertimbang<strong>{percent(data.weighted_f1)}</strong>
              </div>
            </div>
            <p>
              Pembanding kelas mayoritas mencapai akurasi {percent(data.majority.accuracy)} dan Macro-F1{" "}
              {data.majority.macro_f1.toFixed(4).replace(".", ",")}.
            </p>
            <p className="muted">
              {data.train_rows.toLocaleString("id-ID")} data latih ·{" "}
              {data.test_rows.toLocaleString("id-ID")} data uji ·{" "}
              {new Date(data.evaluated_at_utc).toLocaleDateString("id-ID", {
                dateStyle: "long",
                timeZone: "UTC",
              })}{" "}
              UTC
            </p>
          </section>
          <section className="panel">
            <h2>Kinerja per kelas</h2>
            <ScrollTable label="Kinerja per kelas">
              <thead>
                <tr>
                  <th>Kelas</th>
                  <th>Presisi</th>
                  <th>Recall</th>
                  <th>F1</th>
                  <th>Jumlah</th>
                </tr>
              </thead>
              <tbody>
                {labels.map((label) => {
                  const item = data.per_class[label];
                  return (
                    <tr key={label}>
                      <td>
                        <Label value={label} />
                      </td>
                      <td>{percent(item.precision)}</td>
                      <td>{percent(item.recall)}</td>
                      <td>{percent(item.f1)}</td>
                      <td>{item.support}</td>
                    </tr>
                  );
                })}
              </tbody>
            </ScrollTable>
            <p className="notice">
              Presisi netral rendah. Banyak prediksi netral memiliki label aktual yang berbeda. Skor
              model belum dikalibrasi.
            </p>
          </section>
          <section className="panel">
            <h2>Matriks kebingungan</h2>
            <p>Baris menunjukkan kelas aktual dan kolom menunjukkan prediksi model.</p>
            <ScrollTable label="Matriks kebingungan">
              <thead>
                <tr>
                  <th>Aktual ↓ / Prediksi →</th>
                  {data.labels.map((label) => (
                    <th key={label}>{names[label]}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.labels.map((label, i) => (
                  <tr key={label}>
                    <th scope="row">{names[label]}</th>
                    {data.labels.map((target, j) => (
                      <td className={i === j ? "hit" : ""} key={target}>
                        {data.confusion_matrix[i][j]}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </ScrollTable>
            <p className="muted">
              Paket {data.package_version} · SHA-256 model <code>{data.model_sha256}</code>
            </p>
          </section>
        </>
      )}
    </>
  );
}
