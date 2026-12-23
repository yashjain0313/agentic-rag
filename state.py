from typing import TypedDict
from langchain_core.documents import Document


class GraphState(TypedDict, total=False):

    question: str
    search_query: str
    documents: list[Document]
    flow_id: str
    route: str
    relevant: bool
    source: str
    answer: str
    retry_count: int