from pathlib import Path
from datasets import load_dataset
import json

BASE = Path("data_official")
BASE.mkdir(exist_ok=True)

languages = {
    "fr": "french",
    "en": "english",
    "ar": "arabic",
}

base_url = (
    "https://huggingface.co/datasets/"
    "cardiffnlp/tweet_sentiment_multilingual/resolve/"
    "refs%2Fconvert%2Fparquet"
)

for lang, config in languages.items():
    print(f"\nChargement : {lang} ({config})")

    files = {
        split: f"{base_url}/{config}/{split}/0000.parquet"
        for split in ["train", "validation", "test"]
    }

    dataset = load_dataset("parquet", data_files=files)

    for split, rows in dataset.items():
        output = BASE / f"{split}_{lang}.jsonl"

        with output.open("w", encoding="utf-8") as f:
            for row in rows:
                record = {
                    "text": row["text"],
                    "label": int(row["label"]),
                }
                f.write(json.dumps(record, ensure_ascii=False) + "\n")

        print(f"  {output} : {len(rows)} textes")

print("\nTerminé ! Les fichiers originaux n'ont pas été modifiés.")
