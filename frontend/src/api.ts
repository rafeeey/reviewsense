export const labels = ["NEGATIVE", "NEUTRAL", "POSITIVE"] as const;
type Label = (typeof labels)[number];
export type Outcome = Label | "UNKNOWN";
export const names = {
  NEGATIVE: "Negatif",
  NEUTRAL: "Netral",
  POSITIVE: "Positif",
  UNKNOWN: "Tidak dikenali",
};
type Result = {
  prediction: Outcome;
  model_score: number | null;
  has_known_vocabulary: boolean;
  scores: Record<Label, number> | null;
};
export type Detail = {
  model_sha256: string;
  result: Result;
  reason: string | null;
  explanation: null | {
    intercept: number;
    decision_score: number;
    remainder: number;
    terms_withheld: boolean;
    contributions: { term: string; contribution: number }[];
  };
};
type Term = {
  phrase: string;
  support: number;
  eligible: number;
  prevalence: number;
  comparator_prevalence: number | null;
  contrast_pp: number | null;
};
export type Batch = {
  model_sha256: string;
  rows: { row: number; review: string; result: Result }[];
  summary: {
    total: number;
    known: number;
    unknown: number;
    summary: string;
    distribution: { label: Outcome; count: number; percentage: number }[];
  };
  keywords: { POSITIVE: Term[]; NEGATIVE: Term[] };
};
type Measures = { accuracy: number; macro_f1: number; weighted_f1: number };
export type Metrics = Measures & {
  model_sha256: string;
  package_version: string;
  labels: Label[];
  evaluated_at_utc: string;
  train_rows: number;
  test_rows: number;
  majority: Measures;
  confusion_matrix: number[][];
  per_class: Record<Label, { precision: number; recall: number; f1: number; support: number }>;
};

const probability = (n: number) => Number.isFinite(n) && n >= 0 && n <= 1;
const count = (n: number) => Number.isInteger(n) && n >= 0;
function validResult(result: Result) {
  if (!result) return false;
  const { prediction, model_score, scores, has_known_vocabulary: known } = result;
  if (prediction === "UNKNOWN") return known === false && model_score === null && scores === null;
  if (known !== true || !labels.includes(prediction) || !scores || model_score === null) return false;
  const values = labels.map((label) => scores[label]);
  return (
    values.every(probability) &&
    Math.abs(values.reduce((x, y) => x + y, 0) - 1) < 1e-8 &&
    model_score === Math.max(...values) &&
    model_score === scores[prediction]
  );
}

function validDetail({ result, explanation: e, reason }: Detail) {
  if (!validResult(result)) return false;
  if (result.prediction === "UNKNOWN") return e === null && reason === "no_known_vocabulary";
  return (
    reason === null &&
    e &&
    [e.decision_score, e.intercept, e.remainder].every(Number.isFinite) &&
    typeof e.terms_withheld === "boolean" &&
    Array.isArray(e.contributions) &&
    e.contributions.every((c) => typeof c?.term === "string" && Number.isFinite(c.contribution))
  );
}

function validTerms(terms: Term[]) {
  return (
    Array.isArray(terms) &&
    terms.every(
      (t) =>
        typeof t?.phrase === "string" &&
        count(t.support) &&
        count(t.eligible) &&
        probability(t.prevalence) &&
        (t.comparator_prevalence === null
          ? t.contrast_pp === null
          : probability(t.comparator_prevalence) && Number.isFinite(t.contrast_pp)),
    )
  );
}

function validBatch({ rows, summary: s, keywords: k }: Batch) {
  if (!Array.isArray(rows) || !rows.length || rows.length !== s?.total) return false;

  const counts: Record<Outcome, number> = { NEGATIVE: 0, NEUTRAL: 0, POSITIVE: 0, UNKNOWN: 0 };
  for (const [i, row] of rows.entries()) {
    if (row?.row !== i + 1 || typeof row.review !== "string" || !validResult(row.result)) return false;
    counts[row.result.prediction]++;
  }

  const order = [...labels, "UNKNOWN"] as const;
  return (
    s.unknown === counts.UNKNOWN &&
    s.known === rows.length - counts.UNKNOWN &&
    typeof s.summary === "string" &&
    s.summary.trim().length > 0 &&
    Array.isArray(s.distribution) &&
    s.distribution.length === order.length &&
    order.every((label, i) => {
      const group = s.distribution[i];
      return (
        group?.label === label &&
        group.count === counts[label] &&
        group.percentage === (100 * counts[label]) / rows.length
      );
    }) &&
    validTerms(k?.POSITIVE) &&
    validTerms(k?.NEGATIVE)
  );
}

function validMetrics(data: Metrics) {
  return (
    [data, data.majority].every(
      (m) => m && [m.accuracy, m.macro_f1, m.weighted_f1].every(probability),
    ) &&
    typeof data.package_version === "string" &&
    Number.isFinite(Date.parse(data.evaluated_at_utc)) &&
    count(data.train_rows) &&
    count(data.test_rows) &&
    Array.isArray(data.labels) &&
    data.labels.length === 3 &&
    labels.every((label, i) => {
      const scores = data.per_class?.[label];
      const row = data.confusion_matrix?.[i];
      return (
        data.labels[i] === label &&
        Array.isArray(row) &&
        row.length === 3 &&
        row.every(count) &&
        scores &&
        count(scores.support) &&
        [scores.precision, scores.recall, scores.f1].every(probability)
      );
    })
  );
}

const messages: Record<number, string> = {
  400: "Format data tidak valid. Periksa kutipan dan simpan CSV sebagai UTF-8.",
  408: "Waktu unggah habis. Coba lagi.",
  409: "Versi model berubah. Analisis ulang berkas Anda.",
  413: "Ukuran data melebihi batas.",
  415: "Jenis berkas tidak didukung.",
  422: "Periksa kolom review dan isi setiap baris dengan teks yang memuat huruf.",
  429: "Model sedang sibuk. Coba lagi sebentar.",
  503: "Model belum tersedia. Coba lagi sebentar.",
};
export class Problem extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

const types = {
  csv: "text/csv",
  xlsx: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
};
export async function request<T>(
  path: string,
  signal: AbortSignal,
  input?: string | File,
  format?: keyof typeof types,
  sha?: string,
): Promise<T> {
  const headers = new Headers({ Accept: format ? types[format] : "application/json" });
  if (sha) headers.set("X-Expected-Model-SHA256", sha);
  let body: FormData | string | undefined;
  if (input instanceof File) {
    body = new FormData();
    body.append("file", input);
  } else if (input !== undefined) {
    headers.set("Content-Type", "application/json");
    body = JSON.stringify({ review: input });
  }
  const response = await fetch(`/api/v1/${path}`, {
    method: body ? "POST" : "GET",
    body,
    headers,
    signal,
    cache: "no-store",
  });
  const mime = response.headers.get("Content-Type")?.split(";")[0];
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    const row = data?.error?.row;
    const prefix = Number.isInteger(row) ? `Baris ${row}. ` : "";
    const code = data?.error?.code;
    const message =
      code === "invalid_review"
        ? "Ulasan harus memuat huruf dan maksimal 5.000 karakter."
        : code === "invalid_header"
          ? "Gunakan satu kolom review dan maksimal 64 nama kolom unik."
          : code === "too_many_rows"
            ? "Maksimal 5.000 ulasan."
            : messages[response.status];
    throw new Problem(response.status, prefix + (message ?? "Permintaan gagal. Coba lagi."));
  }
  if (format) {
    if (mime !== types[format]) throw new Problem(0, "Format unduhan tidak sesuai. Coba lagi.");
    if (response.headers.get("X-Model-SHA256") !== sha) throw new Problem(409, messages[409]);
    const blob = await response.blob();
    signal.throwIfAborted();
    if (!blob.size) throw new Problem(0, "Berkas unduhan kosong.");
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = `reviewsense.${format}`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    return undefined as T;
  }
  if (mime !== "application/json") throw new Problem(0, "Format respons tidak sesuai.");
  const payload = await response.json().catch(() => null);
  if (!/^[a-f0-9]{64}$/.test(payload?.model_sha256))
    throw new Problem(0, "Identitas model tidak valid.");
  const valid =
    path === "explain"
      ? validDetail(payload)
      : path === "analyze/batch"
        ? validBatch(payload)
        : validMetrics(payload);
  if (!valid) throw new Problem(0, "Format respons tidak sesuai. Coba lagi.");
  return payload;
}
