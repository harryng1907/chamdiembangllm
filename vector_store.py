import chromadb
from sentence_transformers import SentenceTransformer
import re
import os

class KnowledgeBase:
    def __init__(self, file_path="vidu.txt"):
        # 1. SETUP VECTOR DATABASE (ChromaDB)
        # We save it to disk (./chroma_db) so we don't have to rebuild it every restart
        self.chroma_client = chromadb.PersistentClient(path="./chroma_db")
        
        # Create or Get a collection (think of this as a SQL Table)
        self.collection = self.chroma_client.get_or_create_collection(name="grading_rules")
        
        # 2. LOAD EMBEDDING MODEL (The Translator)
        # 'all-MiniLM-L6-v2' is the industry standard for fast, local CPU embeddings.
        print("⏳ Loading Embedding Model (This happens once)...")
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        print("✅ Model Loaded!")

        # 3. AUTO-INGEST DATA
        # If the DB is empty, we load from file.
        if self.collection.count() == 0:
            print("📭 Database is empty. Ingesting data from file...")
            self.ingest_data(file_path)
        else:
            print(f"📚 Database loaded with {self.collection.count()} documents.")

    def ingest_data(self, file_path):
        """Reads text file, parses Q&A, and vectorizes them."""
        if not os.path.exists(file_path):
            print(f"⚠️ Error: File {file_path} not found.")
            return

        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Regex to find "Hỏi: ... Đáp án: ..." blocks
        pattern = r"Hỏi:\s*(.*?)\n+Đáp án:\s*(.*?)(?=\n\n|\nHỏi|\nCÂU HỎI|$)"
        matches = re.findall(pattern, content, re.DOTALL)

        if not matches:
            print("⚠️ No valid Q&A pairs found in file.")
            return

        ids = []
        documents = [] # This is what we search against
        metadatas = [] # This is the extra data we retrieve

        print(f"📥 Processing {len(matches)} Q&A pairs...")

        for i, (q, a) in enumerate(matches):
            clean_q = q.strip()
            clean_a = a.strip()
            
            # ID must be unique string
            ids.append(f"doc_{i}")
            
            # We vectorise the QUESTION so when user asks a similar question, we match it.
            documents.append(clean_q) 
            
            # We store the Answer as metadata to retrieve later
            metadatas.append({"question": clean_q, "ground_truth": clean_a})


        self.collection.add(
            documents=documents,
            metadatas=metadatas,
            ids=ids
        )
        print("✅ Data Ingestion Complete!")

    def search(self, query_text, n_results=1):
        """
        Semantic Search: Finds the most relevant Question in the DB 
        based on meaning, not just keywords.
        """
        results = self.collection.query(
            query_texts=[query_text],
            n_results=n_results
        )
        
        # Check if we found anything
        if not results['ids'][0]:
            return None

        # Return the top match data
        top_match = results['metadatas'][0][0]
        return {
            "matched_question": top_match['question'],
            "ground_truth": top_match['ground_truth']
        }

    def get_all_questions(self):
        """Helper for the UI dropdown"""
        all_data = self.collection.get()
        results = []
        if all_data['metadatas']:
            for meta in all_data['metadatas']:
                results.append({
                    "q": meta['question'],
                    "ground_truth": meta['ground_truth']
                })
        return results