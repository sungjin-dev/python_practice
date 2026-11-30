from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR.parent / ".vscode" / "data" / "sales.csv"
DB_PATH = BASE_DIR /"database"/"customer.db" 

# 터미널	pathlib	차이
# cd ..	.parent	cd는 현재 작업 위치가 바뀌고, .parent는 새 경로 객체만 반환
# cd data	/ "data"	/도 경로를 이어 붙이기만 함