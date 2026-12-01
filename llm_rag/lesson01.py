from helpers import lexical_answer, sample_documents

documents = sample_documents()
result = lexical_answer(documents, "반품 기한")
print(result["answer"])
print([source["name"] for source in result["sources"]])
unknown = lexical_answer(documents, "화성 중력")
print(unknown["answer"])