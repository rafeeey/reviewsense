from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "data" / "raw" / "WeightedSentimentTelemedicineDataset.csv"
MODEL_FILE = ROOT / "models" / "sentiment.joblib"
REPORTS = ROOT / "reports"
SEED = 42
LABELS = ["NEGATIVE", "NEUTRAL", "POSITIVE"]
DISPLAY_LABELS = {"NEGATIVE": "Negatif", "NEUTRAL": "Netral", "POSITIVE": "Positif"}
DATA_URL = (
    "https://data.mendeley.com/public-files/datasets/rmmmf2dp8d/files/"
    "f6e62163-a8cf-45dd-805d-ec69e3e47407/file_downloaded"
)
DATA_SHA256 = "0683edcdd9ce0263cb01efc4fc76703f89f245b23bd5bc0990ede0b14f248155"
SOURCE_URL = "https://data.mendeley.com/datasets/rmmmf2dp8d/2"
