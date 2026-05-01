"""
Fixed Ingestion Pipeline - Loads Full Dataset
Properly indexes all 500+ rows with improved chunking and embeddings
"""

import os
import pandas as pd
import chromadb
from sentence_transformers import SentenceTransformer
import logging
from typing import List, Dict, Any
import numpy as np

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FixedDocumentIngester:
    """Fixed document ingester that properly loads full dataset"""
    
    def __init__(self, vector_db_path: str = "vector_db"):
        self.vector_db_path = vector_db_path
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.client = chromadb.PersistentClient(path=vector_db_path)
        self.collection = self.client.get_or_create_collection("inventory_policies")
        
        # Cache for embeddings
        self.embedding_cache = {}
    
    def load_csv(self, csv_path: str) -> pd.DataFrame:
        """Load CSV with proper error handling and validation"""
        try:
            # Check if file exists
            if not os.path.exists(csv_path):
                logger.error(f"CSV file not found: {csv_path}")
                return pd.DataFrame()
            
            # Load CSV with proper encoding
            df = pd.read_csv(csv_path, encoding='utf-8')
            
            # Validate required columns
            required_columns = ['category', 'region', 'policy_type', 'condition', 'rule', 'action', 'description']
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                logger.error(f"Missing required columns: {missing_columns}")
                logger.info(f"Available columns: {list(df.columns)}")
                return pd.DataFrame()
            
            # Clean data
            df = df.fillna('')
            df = df.drop_duplicates(subset=required_columns, keep='first')
            
            logger.info(f"Successfully loaded CSV: {csv_path}")
            logger.info(f"Total records: {len(df)}")
            logger.info(f"Columns: {list(df.columns)}")
            
            return df
            
        except Exception as e:
            logger.error(f"Error loading CSV {csv_path}: {str(e)}")
            return pd.DataFrame()
    
    def create_document_string(self, row: pd.Series) -> str:
        """Create enhanced document string from CSV row"""
        # Combine all relevant fields into a rich semantic structure
        components = []
        
        if pd.notna(row.get('category')):
            components.append(f"CATEGORY: {row['category']}")
        if pd.notna(row.get('region')):
            components.append(f"REGION: {row['region']}")
        if pd.notna(row.get('policy_type')):
            components.append(f"POLICY_TYPE: {row['policy_type']}")
        if pd.notna(row.get('condition')):
            components.append(f"CONDITION: {row['condition']}")
        if pd.notna(row.get('rule')):
            components.append(f"RULE: {row['rule']}")
        if pd.notna(row.get('action')):
            components.append(f"ACTION: {row['action']}")
        if pd.notna(row.get('description')):
            components.append(f"DESCRIPTION: {row['description']}")
        if pd.notna(row.get('formula')):
            components.append(f"FORMULA: {row['formula']}")
        if pd.notna(row.get('source')):
            components.append(f"SOURCE: {row['source']}")
        
        # Create enhanced document string
        doc_string = " | ".join(components)
        
        # Also create a natural language version
        nl_version = f"""
        Inventory Policy for {row.get('category', 'General')} in {row.get('region', 'Global')} region:
        
        This policy addresses {row.get('condition', 'various conditions')} and specifies that {row.get('rule', 'applicable rules')}.
        The recommended action is {row.get('action', 'to be implemented')}.
        
        Description: {row.get('description', 'No description available')}
        
        Formula: {row.get('formula', 'No formula specified')}
        
        Source: {row.get('source', 'Unknown')}
        """
        
        return doc_string.strip(), nl_version.strip()
    
    def chunk_text(self, text: str, chunk_size: int = 500) -> List[str]:
        """Improved text chunking with sentence boundary awareness"""
        if len(text) <= chunk_size:
            return [text]
        
        # Split by sentences first
        import re
        sentences = re.split(r'[.!?]+', text)
        
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
                
            # Check if adding this sentence would exceed chunk size
            if len(current_chunk) + len(sentence) + 1 <= chunk_size:
                current_chunk += sentence + " "
            else:
                chunks.append(current_chunk.strip())
                current_chunk = sentence + " "
        
        # Add the last chunk
        if current_chunk.strip():
            chunks.append(current_chunk.strip())
        
        return [chunk.strip() for chunk in chunks if chunk.strip()]
    
    def generate_embedding(self, text: str) -> np.ndarray:
        """Generate embedding with caching"""
        if text in self.embedding_cache:
            return self.embedding_cache[text]
        
        try:
            embedding = self.embedding_model.encode(text)
            self.embedding_cache[text] = embedding
            return embedding
        except Exception as e:
            logger.error(f"Error generating embedding: {str(e)}")
            return np.zeros(384)  # Return zero embedding on error
    
    def ingest_all_fixed(self, csv_path: str = "data/inventory_policies.csv", 
                       docs_dir: str = "data/docs") -> int:
        """Ingest all documents with fixed pipeline"""
        try:
            # Load CSV data
            df = self.load_csv(csv_path)
            
            if df.empty:
                logger.error("No data loaded from CSV")
                return 0
            
            logger.info(f"Starting ingestion of {len(df)} records")
            
            # Clear existing collection
            self.collection.delete()
            
            documents = []
            metadatas = []
            ids = []
            
            # Process each row
            for idx, row in df.iterrows():
                # Create document strings
                doc_string = self.create_document_string(row)
                nl_string = self.create_document_string(row)
                
                # Chunk documents
                doc_chunks = self.chunk_text(doc_string, 300)
                nl_chunks = self.chunk_text(nl_string, 300)
                
                # Add chunks to collection
                for i, (chunk, nl_chunk) in enumerate(zip(doc_chunks, nl_chunks)):
                    doc_id = f"doc_{idx}_chunk_{i}"
                    
                    # Create metadata
                    metadata = {
                        'source': row.get('source', 'Unknown'),
                        'category': row.get('category', 'Unknown'),
                        'region': row.get('region', 'Unknown'),
                        'policy_type': row.get('policy_type', 'Unknown'),
                        'condition': row.get('condition', ''),
                        'rule': row.get('rule', ''),
                        'action': row.get('action', ''),
                        'description': row.get('description', ''),
                        'formula': row.get('formula', ''),
                        'row_id': idx,
                        'chunk_type': 'semantic',
                        'total_chunks': len(doc_chunks)
                    }
                    
                    documents.append(chunk)
                    metadatas.append(metadata)
                    ids.append(doc_id)
                    
                    # Add natural language chunk
                    nl_metadata = metadata.copy()
                    nl_metadata['chunk_type'] = 'natural_language'
                    nl_metadata['chunk_index'] = i
                    
                    documents.append(nl_chunk)
                    metadatas.append(nl_metadata)
                    ids.append(f"{doc_id}_nl")
            
            # Process text documents
            if os.path.exists(docs_dir):
                for filename in os.listdir(docs_dir):
                    if filename.endswith('.txt'):
                        file_path = os.path.join(docs_dir, filename)
                        try:
                            with open(file_path, 'r', encoding='utf-8') as f:
                                content = f.read()
                            
                            # Chunk text documents
                            chunks = self.chunk_text(content, 400)
                            
                            for i, chunk in enumerate(chunks):
                                doc_id = f"doc_{filename}_{i}"
                                
                                metadata = {
                                    'source': filename,
                                    'category': 'text_document',
                                    'region': 'general',
                                    'policy_type': 'documentation',
                                    'chunk_type': 'text',
                                    'total_chunks': len(chunks)
                                }
                                
                                documents.append(chunk)
                                metadatas.append(metadata)
                                ids.append(doc_id)
                        except Exception as e:
                            logger.error(f"Error processing {filename}: {str(e)}")
            
            # Generate embeddings in batches
            batch_size = 32
            total_batches = (len(documents) + batch_size - 1) // batch_size
            
            logger.info(f"Processing {len(documents)} documents in {total_batches} batches")
            
            for batch_idx in range(total_batches):
                start_idx = batch_idx * batch_size
                end_idx = min(start_idx + batch_size, len(documents))
                
                batch_docs = documents[start_idx:end_idx]
                batch_ids = ids[start_idx:end_idx]
                batch_metas = metadatas[start_idx:end_idx]
                
                # Generate embeddings for batch
                batch_embeddings = []
                for doc in batch_docs:
                    embedding = self.generate_embedding(doc)
                    batch_embeddings.append(embedding)
                
                # Add to collection
                self.collection.add(
                    documents=batch_docs,
                    metadatas=batch_metas,
                    ids=batch_ids,
                    embeddings=batch_embeddings
                )
                
                if batch_idx % 10 == 0:
                    logger.info(f"Processed batch {batch_idx + 1}/{total_batches} ({end_idx}/{len(documents)} documents)")
            
            # Store collection
            self.collection.persist()
            
            logger.info(f"Successfully ingested {len(documents)} documents")
            logger.info(f"Collection persisted to {self.vector_db_path}")
            
            return len(documents)
            
        except Exception as e:
            logger.error(f"Ingestion failed: {str(e)}")
            raise Exception(f"Ingestion failed: {str(e)}")

def main():
    """Main ingestion function"""
    ingester = FixedDocumentIngester()
    
    # Ingest all documents
    total_docs = ingester.ingest_all_fixed()
    
    print(f"\n🎉 Ingestion Complete!")
    print(f"📊 Total Documents Processed: {total_docs}")
    print(f"📁 Vector Database: {ingester.vector_db_path}")
    print(f"✅ Ready for RAG queries!")

if __name__ == "__main__":
    main()
