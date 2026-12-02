from llama_index.core import VectorStoreIndex
from llama_index.core.embeddings import MockEmbedding
from llama_index.core.node_parser import SentenceSplitter
from helpers import sample_documents

documents = sample_documents()
splitter = SentenceSplitter(chunk_size=128, chunk_overlap=16)
index = VectorStoreIndex.from_documents(
    documents, embed_model = MockEmbedding(embed_dim=8),
    transformations=[splitter]
)
nodes = index.as_retriever(similarity_top_k=2).retrieve("반품 기한")
print("반환 노드 수:", len(nodes))
print("모의 벡터이므로 의미 검색 품질을 평가하지 않습니다.")