import logging
import string

from functools import lru_cache
from langchain_community.chat_models import GigaChat
from langchain_classic.retrievers import EnsembleRetriever
from langchain_community.retrievers import BM25Retriever
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_community.document_loaders import JSONLoader, WebBaseLoader
from config import EMBEDDING_MODEL, GIGACHAT_API_KEY, GIGACHAT_BASE_URL

logger = logging.getLogger(__name__)


def tokenize(text: str):
    return text.lower().translate(str.maketrans("", "", string.punctuation)).split(" ")


@lru_cache(maxsize=1)
def _load_split_documents():
    json_files = ["data/json/shelf_life.json", "data/json/shelf_life_documentation.json"]
    json_docs = []

    for file_path in json_files:
        loader = JSONLoader(
            file_path=file_path,
            jq_schema=".",
            text_content=False
        )

        json_docs.extend(loader.load())

    web_sources = [
        "https://mskstandart.ru/publikatsii/sroki-hraneniya-produktov-v-holodilnoy-i-morozilnoy-kamere.html",
        "https://www.polair-shop.ru/articles/sroki-hraneniya-razlichnyh-produktov-v-holodilnike-i-morozilke/",
        "https://dzen.ru/a/ZsxNm6aEXEfJ0491"
    ]
    web_loader = WebBaseLoader(web_sources)
    web_docs = web_loader.load()

    all_docs = json_docs + web_docs

    text_splitter = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=80)
    split_docs = text_splitter.split_documents(all_docs)
    logger.info("Inventory documents loaded and split (count=%s)", len(split_docs))

    return split_docs


@lru_cache(maxsize=1)
def get_inventory_retriever() -> EnsembleRetriever:
    split_docs = _load_split_documents()

    model_kwargs = {'device': 'cpu'}
    encode_kwargs = {'normalize_embeddings': False}

    embedding = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs=model_kwargs,
        encode_kwargs=encode_kwargs
    )

    vector_store = FAISS.from_documents(split_docs, embedding=embedding)
    embedding_retriever = vector_store.as_retriever(search_kwargs={"k": 4})

    bm25_retriever = BM25Retriever.from_documents(
        documents=split_docs,
        preprocess_func=tokenize,
        k=4,
    )

    ensemble_retriever = EnsembleRetriever(
        retrievers=[embedding_retriever, bm25_retriever],
        weights=[0.6, 0.4],
    )

    logger.info("Inventory retrievers initialized and cached")
    return ensemble_retriever


@lru_cache(maxsize=1)
def get_llm() -> GigaChat:
    logger.info("Initializing GigaChat client")

    return GigaChat(
        credentials=GIGACHAT_API_KEY,
        model=GIGACHAT_BASE_URL,
        verify_ssl_certs=False
    )
