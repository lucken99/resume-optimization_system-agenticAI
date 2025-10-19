import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any
from backend.config import get_settings


class VectorService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        settings = get_settings()
        self.client = chromadb.Client(Settings(
            persist_directory=settings.chroma_persist_directory,
            anonymized_telemetry=False
        ))

        self.resumes_collection = self.client.get_or_create_collection(
            name="resumes",
            metadata={"hnsw:space": "cosine"}
        )

        self.job_descriptions_collection = self.client.get_or_create_collection(
            name="job_descriptions",
            metadata={"hnsw:space": "cosine"}
        )

        self._initialized = True

    def store_resume(self, conversation_id: str, resume_text: str, metadata: Dict[str, Any] = None):
        """Store resume embeddings"""
        try:
            self.resumes_collection.add(
                documents=[resume_text],
                ids=[conversation_id],
                metadatas=[metadata or {}]
            )
        except Exception as e:
            print(f"Error storing resume: {e}")

    def store_job_description(self, job_id: str, job_description: str, metadata: Dict[str, Any] = None):
        """Store job description embeddings"""
        try:
            self.job_descriptions_collection.add(
                documents=[job_description],
                ids=[job_id],
                metadatas=[metadata or {}]
            )
        except Exception as e:
            print(f"Error storing job description: {e}")

    def find_similar_resumes(self, query_text: str, n_results: int = 5) -> List[Dict[str, Any]]:
        """Find similar resumes based on query"""
        try:
            results = self.resumes_collection.query(
                query_texts=[query_text],
                n_results=n_results
            )
            return results
        except Exception as e:
            print(f"Error finding similar resumes: {e}")
            return []

    def find_similar_jobs(self, resume_text: str, n_results: int = 5) -> List[Dict[str, Any]]:
        """Find similar job descriptions based on resume"""
        try:
            results = self.job_descriptions_collection.query(
                query_texts=[resume_text],
                n_results=n_results
            )
            return results
        except Exception as e:
            print(f"Error finding similar jobs: {e}")
            return []