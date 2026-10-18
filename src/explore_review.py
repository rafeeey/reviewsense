import pandas as pd
from pathlib import Path

reviews = pd.DataFrame({
    "review": [
        "aplikasinya mudah dipakai",
        "sering error pas dibuka",
        "lumayan membantu",
    ],
    "sentiment": [
        "positif",
        "negatif",
        "positif",
    ],
})

print(reviews)
print("Ukuran tabel:", reviews.shape)
print("\nJumlah ulasan per sentimen:")
print(reviews["sentiment"].value_counts())

negative_reviews = reviews[
    reviews["sentiment"] == "negatif"
]

print("\nUlasan negatif:")
print(negative_reviews)

project_dir = Path(__file__).resolve().parents[1]
output_path = project_dir / "data" / "processed" / "sample_reviews.csv"

reviews.to_csv(output_path, index=False)

print("\nData tersimpan di:", output_path)