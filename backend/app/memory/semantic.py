import logging 
import numpy as np
import faiss
import cohere
from typing import List, Dict, Any
from pathlib import Path

from app.memory.base import MemoryBase
from app.config import config


class SemanticMemory(MemoryBase):
    """
    Semantic memory using Cohere embeddings + FAISS.
    Store industry reports for RAG retrieval.
    """

    def __init__(self, data_path: str = None):
        self.co = cohere.Client(config.COHERE_API_KEY)
        self.index = None
        self.documents = []
        self.metadata = []

        if data_path:
            self._load_and_index_data(data_path)

    
    def _load_and_index_data(self, data_path: str):
        """ Load documents and build FAISS index"""
        import json

        with open(data_path, 'r') as f:
            data = json.load(f)
            documents = data.get("documents", [])

        logging.info(f"Building semantic index with {len(documents)} documents")

        for doc in documents:
            text = doc["text"]
            self.documents.append(text)
            self.metadata.append(doc.get("metadata", {}))

        response = self.co.embed(
            texts=self.documents,
            model="embed-english-v3.0",
            input_type = "search_document"
        )

        embeddings = np.array(response.embeddings).astype('float32')

        dimension = embeddings.shape[1]
        self.index = faiss.IndexFlatL2(dimension)
        self.index.add(embeddings)

        logging.info(f"FAISS index built with {len(self.documents)} vectors")


    def search(self, query: str, k: int = 3) -> List[Dict[str, Any]]:
        """ 
        Search for relevant documents given a query
        """                                         

        if not self.index:
            return []

        response = self.co.embed(
            texts=[query],
            model="embed-english-v3.0",
            input_type = "search_query"
        )
    
        query_embedding = np.array(response.embeddings).astype('float32')

        # Search FAISS
        k = min(k, len(self.documents))
        distances, indices = self.index.search(query_embedding, k)

        results = []

        for i, idx in enumerate(indices[0]):
            similarity = 1 / (1 + distances[0][i])  
            results.append({
                "content": self.documents[idx],
                "metadata": self.metadata[idx],
                "similarity": float(similarity)
            })

        return results


    
    def store(self, key: str, value: Any):
        """
        Add new document (not implemented for MVP)
        """

        logging.warning("SemanticMemory store not implemented")
        return False
    

    def retrieve(self, key: str) -> Any:
        """Retrieve by key"""
        return None
    
    def update(self, key: str, value: Any) -> bool:
        return False
    
    def delete(self, key: str) -> bool:
        return False


