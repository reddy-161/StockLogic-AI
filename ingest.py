"""
Document ingestion pipeline for StockLogic AI
Loads CSV and text files, converts to text chunks, generates embeddings, stores in ChromaDB
"""

import pandas as pd
import csv
import os
import hashlib
import re
from pathlib import Path
from typing import List, Dict, Any
from sentence_transformers import SentenceTransformer
import chromadb
from chromadb.config import Settings
import logging

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

class DocumentIngester:
    def __init__(self, vector_db_path: str = "vector_db"):
        self.vector_db_path = vector_db_path
        # Use lightweight model for faster embeddings
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.client = chromadb.PersistentClient(path=vector_db_path)
        self.collection = None
        self.collection_name = "inventory_policies"

    def _resolve_path(self, file_path: str) -> str:
        """Resolve a dataset path relative to the project root when needed."""
        candidate = Path(file_path)
        if candidate.exists():
            return str(candidate)

        project_root = Path(__file__).resolve().parent
        fallback = project_root / file_path
        if fallback.exists():
            return str(fallback)

        return str(candidate)

    def _safe_value(self, value: Any) -> str:
        """Normalize CSV cell values into clean strings for embeddings."""
        if pd.isna(value) or value is None:
            return ""

        val_str = re.sub(r"\s+", " ", str(value)).strip()
        return val_str
        
    def load_csv_data(self, csv_path: str) -> List[Dict[str, Any]]:
        """Load CSV data with 8 columns: category, region, policy_type, condition, rule, action, description, source"""
        try:
            documents = []
            resolved_csv_path = self._resolve_path(csv_path)
            
            # Use pandas for robust CSV handling
            df = pd.read_csv(resolved_csv_path, encoding='utf-8')
            print(f"Loaded CSV rows: {len(df)} from {resolved_csv_path}")
            logger.info(f"CSV loaded: {len(df)} rows, columns={list(df.columns)}")

            # Normalize column names so the ingest step is resilient to whitespace/casing.
            df.columns = [str(col).strip().lower() for col in df.columns]

            required_cols = ['category', 'region', 'policy_type', 'condition', 'rule', 'action', 'description', 'source']
            for column in required_cols:
                if column not in df.columns:
                    df[column] = ""

            df = df.dropna(how='all').copy()
            df = df.fillna("")
            print(f"Rows after cleanup: {len(df)}")
            
            # Process each row
            for idx, row in df.iterrows():
                category = self._safe_value(row.get('category', ''))
                region = self._safe_value(row.get('region', ''))
                policy_type = self._safe_value(row.get('policy_type', ''))
                condition = self._safe_value(row.get('condition', ''))
                rule = self._safe_value(row.get('rule', ''))
                action = self._safe_value(row.get('action', ''))
                description = self._safe_value(row.get('description', ''))
                source = self._safe_value(row.get('source', ''))
                
                # Skip rows that do not contain any useful policy content.
                if not any([category, region, policy_type, condition, rule, action, description, source]):
                    logger.debug(f"Skipping row {idx}: empty row")
                    continue
                
                # Rich semantic text combining all fields for better embeddings
                text_parts = [
                    f"Category: {category}" if category else "",
                    f"Region: {region}" if region else "",
                    f"Policy Type: {policy_type}" if policy_type else "",
                    f"Condition: {condition}" if condition else "",
                    f"Rule: {rule}" if rule else "",
                    f"Action: {action}" if action else "",
                    f"Description: {description}" if description else "",
                ]
                text_content = " | ".join(part for part in text_parts if part)
                
                # Create metadata for filtering and display
                metadata = {
                    'row_index': str(idx + 1),
                    'category': category or 'Unknown',
                    'region': region or 'Unknown',
                    'policy_type': policy_type or 'Unknown',
                    'condition': condition or 'Unknown',
                    'rule': rule or 'Unknown',
                    'action': action or 'Unknown',
                    'description': description or 'Unknown',
                    'source': source or 'Unknown'
                }
                
                # Generate stable unique ID based on content
                doc_id = hashlib.sha1(f"{idx}|{text_content}".encode('utf-8')).hexdigest()
                
                documents.append({
                    'id': doc_id,
                    'text': text_content.strip(),
                    'metadata': metadata
                })
            
            print(f"Valid CSV documents prepared: {len(documents)}")
            logger.info(f"✓ Loaded {len(documents)} valid documents from {resolved_csv_path}")
            return documents
            
        except Exception as e:
            logger.error(f"✗ Error loading CSV {csv_path}: {str(e)}", exc_info=True)
            return []
    
    def load_text_files(self, docs_dir: str) -> List[Dict[str, Any]]:
        """Load text files from directory"""
        documents = []
        
        if not os.path.exists(docs_dir):
            logger.debug(f"Directory {docs_dir} does not exist (optional)")
            return documents
            
        try:
            for filename in os.listdir(docs_dir):
                if filename.endswith(('.txt', '.md')):
                    try:
                        filepath = os.path.join(docs_dir, filename)
                        with open(filepath, 'r', encoding='utf-8') as f:
                            content = f.read()
                        
                        # Split content into chunks
                        chunks = self.chunk_text(content, chunk_size=1000, overlap=200)
                        
                        for i, chunk in enumerate(chunks):
                            doc_id = hashlib.md5(f"{filename}_{i}".encode()).hexdigest()
                            
                            documents.append({
                                'id': doc_id,
                                'text': chunk,
                                'metadata': {
                                    'source_file': filename,
                                    'chunk_index': str(i),
                                    'file_type': 'text'
                                }
                            })
                        
                        logger.debug(f"Loaded {len(chunks)} chunks from {filename}")
                        
                    except Exception as e:
                        logger.error(f"Error loading file {filename}: {str(e)}")
        except Exception as e:
            logger.debug(f"Error reading docs directory: {str(e)}")
                    
        return documents
    
    def chunk_text(self, text: str, chunk_size: int = 1000, overlap: int = 200) -> List[str]:
        """Split text into overlapping chunks"""
        if len(text) <= chunk_size:
            return [text]
            
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            
            if end >= len(text):
                chunks.append(text[start:])
                break
                
            # Try to break at sentence boundary
            chunk = text[start:end]
            last_period = chunk.rfind('.')
            last_newline = chunk.rfind('\n')
            
            break_point = max(last_period, last_newline)
            
            if break_point > start + chunk_size // 2:
                chunk = text[start:start + break_point + 1]
                end = start + break_point + 1
            
            chunks.append(chunk)
            start = end - overlap
            
        return chunks
    
    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for a list of texts"""
        logger.debug(f"Generating embeddings for {len(texts)} texts using {self.embedding_model.get_sentence_embedding_dimension()}D model...")
        embeddings = self.embedding_model.encode(texts, show_progress_bar=False, normalize_embeddings=True)
        logger.debug(f"✓ Generated {len(embeddings)} embeddings")
        return embeddings.tolist()
    
    def store_documents(self, documents: List[Dict[str, Any]]):
        """Store documents in ChromaDB with fresh collection"""
        if not documents:
            logger.warning("✗ No documents to store")
            return
        
        try:
            # Delete old collection to avoid schema mismatch
            try:
                self.client.delete_collection(self.collection_name)
                logger.debug("Deleted old collection")
            except Exception:
                pass
            
            # Create fresh collection
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={"description": "Inventory policy documents", "hnsw:space": "cosine"}
            )
            logger.debug("Created fresh collection")
            
            texts = [doc['text'] for doc in documents]
            ids = [doc['id'] for doc in documents]
            metadatas = [doc['metadata'] for doc in documents]
            
            # Generate embeddings
            logger.info(f"Generating embeddings for {len(texts)} documents...")
            embeddings = self.generate_embeddings(texts)
            
            # Add to collection in batches so the full dataset is preserved even for larger CSVs.
            logger.info(f"Adding {len(documents)} documents to ChromaDB...")
            batch_size = 100
            for start in range(0, len(documents), batch_size):
                end = start + batch_size
                self.collection.add(
                    documents=texts[start:end],
                    metadatas=metadatas[start:end],
                    ids=ids[start:end],
                    embeddings=embeddings[start:end]
                )
                print(f"Stored documents {start + 1}-{min(end, len(documents))} of {len(documents)}")
            
            # Verify storage
            count = self.collection.count()
            print(f"Stored vectors in ChromaDB: {count}")
            logger.info(f"✓ Successfully stored {count} documents in vector database")
            
        except Exception as e:
            logger.error(f"✗ Error storing documents: {str(e)}", exc_info=True)
            raise
    
    def ingest_all(self, csv_path: str = "data/inventory_rules_500.csv", 
                   docs_dir: str = "data/docs"):
        """Main ingestion function - load CSV then text files"""
        logger.info("=" * 60)
        logger.info("Starting document ingestion pipeline...")
        logger.info("=" * 60)
        
        # Load CSV data (primary source)
        logger.info(f"\n[1/3] Loading CSV from {csv_path}...")
        csv_docs = self.load_csv_data(csv_path)
        
        # Load text files (supplementary)
        logger.info(f"\n[2/3] Loading text files from {docs_dir}...")
        text_docs = self.load_text_files(docs_dir)
        
        # Combine all documents
        all_docs = csv_docs + text_docs
        logger.info(f"\nTotal documents to index: {len(all_docs)} (CSV: {len(csv_docs)}, Text: {len(text_docs)})")
        
        # Store in vector database
        logger.info(f"\n[3/3] Storing documents in ChromaDB...")
        self.store_documents(all_docs)
        
        logger.info("\n" + "=" * 60)
        logger.info(f"✓ Ingestion complete! Total indexed: {len(all_docs)} documents")
        logger.info("=" * 60)
        return len(all_docs)

def main():
    """Main function to run ingestion"""
    ingester = DocumentIngester()
    count = ingester.ingest_all()
    print(f"\n✓ Successfully ingested {count} documents")

if __name__ == "__main__":
    main()
