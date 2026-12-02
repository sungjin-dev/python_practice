from pathlib import Path
import argparse
from llama_index.core import SimpleDirectoryReader
from helpers import html_text, fetch_example_web

root = Path(__file__).resolve().parent / "data"
documents = SimpleDirectoryReader(
    input_files=[str(root / "sample_policy.pdf")]
).load_data()

print("PDF 문서 수:", len(documents))
print(html_text((root/"sample_page.html").read_text(encoding="utf-8")))
parser = argparse.ArgumentParser()
parser.add_argument("--web", action="store_true")  # --web을 쓰지 않으면 외부 웹 요청 없음
if parser.parse_args().web:
    print(fetch_example_web()[:200])