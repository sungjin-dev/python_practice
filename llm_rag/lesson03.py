from pathlib import Path
from llama_index.core import SimpleDirectoryReader

folder = Path(__file__).resolve().parents[1] / "data" / "policies"
files = sorted(str(path) for path in folder.glob("*.txt"))
documents = SimpleDirectoryReader(
    input_files=files, encoding="utf-8", errors="strict"
).load_data()
print("문서 수:", len(documents))
for document in documents:
    print(document.metadata.get("file_name"), document.text[:30])