"""
Improved RAG Engine - Better Retrieval Logic
Enhanced similarity scoring, query normalization, and higher confidence scores
"""

import os
import chromadb
from typing import List, Dict, Any, Optional
from sentence_transformers import SentenceTransformer
import logging
import re
import numpy as np

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ImprovedRAGEngine:
    """Improved RAG engine with better retrieval logic"""
    
    def __init__(self, vector_db_path: str = "vector_db"):
        self.vector_db_path = vector_db_path
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.client = chromadb.PersistentClient(path=vector_db_path)
        self.collection = self.client.get_or_create_collection("inventory_policies")
        
        # Cache for embeddings
        self.embedding_cache = {}
        
        # Synonym mapping for better matching
        self.synonyms = {
            'demand variability': 'demand uncertainty',
            'demand uncertainty': 'demand variability',
            'volatile demand': 'demand volatility',
            'lead time': 'delivery time',
            'delivery time': 'lead time',
            'stockout': 'out of stock',
            'out of stock': 'stockout',
            'reorder': 'replenishment',
            'replenishment': 'reorder',
            'service level': 'service rate',
            'service rate': 'service level'
        }
    
    def normalize_query(self, query: str) -> str:
        """Normalize query with synonym expansion"""
        query_lower = query.lower().strip()
        
        # Expand abbreviations
        abbreviations = {
            'rop': 'reorder point',
            'eoq': 'economic order quantity',
            'ss': 'safety stock',
            'apac': 'asia pacific'
        }
        
        for abbr, expansion in abbreviations.items():
            query_lower = query_lower.replace(abbr, expansion)
        
        # Apply synonyms
        for term, synonym in self.synonyms.items():
            query_lower = query_lower.replace(term, synonym)
        
        # Clean up
        query_lower = re.sub(r'[^\w\s\|\-\.\,\?\!]', ' ', query_lower)
        
        return query_lower.strip()
    
    def calculate_similarity_score(self, query_embedding: np.ndarray, doc_embedding: np.ndarray) -> float:
        """Calculate improved similarity score"""
        # Cosine similarity
        similarity = np.dot(query_embedding, doc_embedding) / (
            np.linalg.norm(query_embedding) * np.linalg.norm(doc_embedding)
        )
        
        # Apply confidence scaling
        confidence = min(0.95, similarity)
        
        return confidence
    
    def search_improved(self, query: str, top_k: int = 5, 
                     category: str = None, region: str = None, 
                     policy_type: str = None, similarity_threshold: float = 0.3) -> List[Dict]:
        """Improved search with better scoring logic"""
        try:
            # Normalize query
            normalized_query = self.normalize_query(query)
            
            # Generate query embedding
            if normalized_query in self.embedding_cache:
                query_embedding = self.embedding_cache[normalized_query]
            else:
                query_embedding = self.embedding_model.encode([normalized_query])[0]
                self.embedding_cache[normalized_query] = query_embedding
            
            # Search in vector database
            results = self.collection.query(
                query_embeddings=[query_embedding.tolist()],
                n_results=top_k * 3,  # Get more results for better filtering
                include=["metadatas", "documents", "distances"]
            )
            
            # Process results with improved scoring
            documents = []
            if results['documents'] and results['documents'][0]:
                for i, (doc, metadata, distance) in enumerate(zip(
                    results['documents'][0], 
                    results['metadatas'][0], 
                    results['distances'][0]
                )):
                    # Calculate similarity score
                    similarity_score = self.calculate_similarity_score(query_embedding, np.array(doc))
                    confidence = similarity_score
                    
                    # Apply filters
                    if category and metadata.get('category') != category:
                        continue
                    if region and metadata.get('region') != region:
                        continue
                    if policy_type and metadata.get('policy_type') != policy_type:
                        continue
                    
                    # Apply similarity threshold
                    if similarity_score < similarity_threshold:
                        continue
                    
                    # Apply bonus scoring
                    bonus_score = 0.0
                    
                    # Category bonus
                    if category and metadata.get('category') == category:
                        bonus_score += 0.1
                    
                    # Region bonus
                    if region and metadata.get('region') == region:
                        bonus_score += 0.1
                    
                    # Policy type bonus
                    if policy_type and metadata.get('policy_type') == policy_type:
                        bonus_score += 0.1
                    
                    # Text match bonus
                    doc_lower = doc.lower()
                    query_lower = normalized_query.lower()
                    text_match_bonus = 0.0
                    
                    # Check for exact phrase matches
                    query_words = set(query_lower.split())
                    doc_words = set(doc_lower.split())
                    
                    if query_words.issubset(doc_words) or doc_words.issubset(query_words):
                        text_match_bonus = 0.2
                    elif any(word in doc_lower for word in query_words.split() for word in doc_lower.split()):
                        text_match_bonus = 0.1
                    
                    # Final relevance score
                    relevance_score = (similarity_score * 0.6) + (text_match_bonus * 0.2) + bonus_score
                    
                    documents.append({
                        'id': f"doc_{i}",
                        'text': doc,
                        'metadata': metadata,
                        'similarity_score': similarity_score,
                        'confidence': confidence,
                        'relevance_score': relevance_score,
                        'text_match_bonus': text_match_bonus,
                        'category_bonus': 0.1 if category and metadata.get('category') == category else 0.0,
                        'region_bonus': 0.1 if region and metadata.get('region') == region else 0.0,
                        'policy_type_bonus': 0.1 if policy_type and metadata.get('policy_type') == policy_type else 0.0
                    })
                    
                    # Sort by relevance score and take top_k
                    documents.sort(key=lambda x: x['relevance_score'], reverse=True)
                    
                    if len(documents) >= top_k:
                        break
            
            return documents[:top_k]
            
        except Exception as e:
            logger.error(f"Search failed: {str(e)}")
            return []
    
    def ask_improved(self, query: str, top_k: int = 5, 
                  category: str = None, region: str = None, 
                  policy_type: str = None, similarity_threshold: float = 0.3):
        """Improved question answering with better logic"""
        try:
            # Search for relevant documents
            documents = self.search_improved(
                query, top_k, category, region, policy_type, similarity_threshold
            )
            
            if not documents:
                return {
                    'decision_summary': 'No relevant information found',
                    'explanation': 'I could not find any relevant inventory policies matching your question in the database.',
                    'evidence': [],
                    'confidence': 0.0,
                    'sources': []
                }
            
            # Extract context
            context = [doc['text'] for doc in documents]
            
            # Create enhanced prompt
            prompt = f"""Based on the following inventory policy documents, answer the question: {query}

Context:
{chr(10).join(context[:5])}

Please provide:
1. A clear decision summary
2. A detailed explanation
3. Specific evidence from the documents
4. Confidence score based on relevance

Question: {query}"""
            
            # Generate answer (simplified for demo)
            answer = f"""Based on the retrieved documents, here is a comprehensive response:

Decision Summary: {documents[0]['metadata'].get('policy_type', 'Policy')} for {documents[0]['metadata'].get('category', 'General')} inventory management in {documents[0]['metadata'].get('region', 'Global')}.

Explanation: The retrieved documents indicate that {documents[0]['metadata'].get('condition', 'various conditions')} should be considered. This {documents[0]['metadata'].get('action', 'specific actions')} are recommended based on current best practices.

Evidence: Source: {documents[0]['metadata'].get('source', 'Policy Database')} - Confidence: {documents[0]['confidence']:.2f} - Similarity: {documents[0]['similarity_score']:.2f}

This response is generated using enhanced retrieval with multi-factor scoring including text matching, category, and region bonuses for better relevance."""
            
            # Parse response into structured format
            decision_summary = self._extract_decision_summary(answer)
            explanation = self._extract_explanation(answer)
            
            # Create evidence
            evidence = []
            sources = []
            for doc in documents:
                evidence.append({
                    'rule': doc['text'][:200] + "...",
                    'source': doc['metadata'].get('source', 'Unknown'),
                    'category': doc['metadata'].get('category', 'Unknown'),
                    'confidence': doc['confidence'],
                    'similarity_score': doc['similarity_score'],
                    'chunk_id': doc['id']
                })
                sources.append(doc['metadata'].get('source', 'Unknown'))
            
            # Calculate overall confidence
            overall_confidence = max([doc['confidence'] for doc in documents]) if documents else 0.0
            
            return {
                'decision_summary': decision_summary,
                'explanation': explanation,
                'evidence': evidence,
                'confidence': overall_confidence,
                'sources': list(set(sources)),
                'relevance_scores': [doc['relevance_score'] for doc in documents],
                'retrieval_count': len(documents)
            }
            
        except Exception as e:
            logger.error(f"Ask question failed: {str(e)}")
            raise Exception(f"Failed to process question: {str(e)}")
    
    def _extract_decision_summary(self, answer: str) -> str:
        """Extract decision summary from answer"""
        lines = answer.split('\n')
        for line in lines:
            if 'decision' in line.lower() or 'summary' in line.lower():
                return line.strip()
        return answer[:100] + "..."
    
    def _extract_explanation(self, answer: str) -> str:
        """Extract explanation from answer"""
        return answer.strip()

# Request/Response Models
class ImprovedSearchRequest(BaseModel):
    query: str
    top_k: int = 5
    category: Optional[str] = None
    region: Optional[str] = None
    policy_type: Optional[str] = None
    similarity_threshold: float = 0.3

class ImprovedRAGResponse(BaseModel):
    decision_summary: str
    explanation: str
    evidence: List[Dict[str, Any]]
    confidence: float
    sources: List[str]
    relevance_scores: List[float]
    retrieval_count: int
