"""
RAG (Retrieval-Augmented Generation) module for StockLogic AI
Handles semantic search, query expansion, and LLM-based answer generation with confidence scoring
"""

import os
import re
import math
import chromadb
from typing import List, Dict, Any, Optional
from sentence_transformers import SentenceTransformer
from pydantic import BaseModel
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

try:
    from openai import OpenAI
except Exception:
    OpenAI = None

try:
    import google.generativeai as genai
except Exception:
    genai = None

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

class SearchRequest(BaseModel):
    query: str
    top_k: int = 8
    category: Optional[str] = None
    region: Optional[str] = None
    policy_type: Optional[str] = None

class Evidence(BaseModel):
    rule: str
    source: str
    category: str
    confidence: float

class RAGResponse(BaseModel):
    decision_summary: str
    explanation: str
    evidence: List[Evidence]
    confidence: float

class RAGEngine:
    def __init__(self, vector_db_path: str = "vector_db"):
        self.vector_db_path = vector_db_path
        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.client = chromadb.PersistentClient(path=vector_db_path)
        
        try:
            self.collection = self.client.get_or_create_collection("inventory_policies")
            count = self.collection.count()
            logger.info(f"✓ Connected to ChromaDB with {count} documents")
        except Exception as e:
            logger.error(f"✗ Failed to connect to ChromaDB: {str(e)}")
            self.collection = None
        
        # Similarity threshold: results below this are filtered out
        self.similarity_threshold = 0.25
        
        # Query expansion synonyms for better matching
        self.query_expansions = {
            # Demand variability synonyms
            "demand variability": ["demand uncertainty", "volatile demand", "demand fluctuation", "forecast error", "unstable demand"],
            "high demand variability": ["demand uncertainty", "volatile demand", "demand fluctuation", "forecast error"],
            "high variability": ["demand uncertainty", "demand fluctuation", "volatile demand", "erratic demand", "unpredictable demand"],
            "variability": ["uncertainty", "fluctuation", "volatility", "erratic", "unpredictable"],
            "demand uncertainty": ["demand variability", "demand fluctuation", "erratic demand"],
            "demand volatility": ["demand variability", "demand uncertainty", "erratic demand"],
            "volatile demand": ["demand variability", "demand uncertainty", "demand fluctuation"],
            "volatile": ["volatile demand", "demand variability", "demand uncertainty", "unstable demand", "erratic demand"],
            "unstable": ["unstable demand", "demand variability", "demand uncertainty", "volatile demand"],
            "demand fluctuation": ["demand variability", "volatile demand", "demand uncertainty"],
            
            # Safety stock synonyms
            "safety stock": ["buffer stock", "reserve inventory", "safety inventory", "buffer inventory"],
            "buffer": ["safety stock", "reserve inventory", "cushion"],
            
            # Reorder point synonyms
            "reorder point": ["rop", "replenishment trigger", "reorder trigger", "replenishment point"],
            "rop": ["reorder point", "replenishment trigger"],
            
            # Lead time synonyms
            "lead time": ["supplier delay", "delivery time", "procurement time", "supply lead time"],
            "delay": ["lead time", "supplier delay", "delivery delay"],
            
            # Stockout synonyms
            "stockout": ["out of stock", "shortage", "stock depletion", "inventory shortage"],
            "shortage": ["stockout", "out of stock", "inventory shortage"],
            
            # Demand spike
            "demand spike": ["surge demand", "peak demand", "demand surge", "demand surge"],
            "peak": ["surge", "spike", "demand spike", "peak demand"],
            
            # Service level
            "service level": ["availability", "fulfillment rate", "stock availability", "service target"],
            "availability": ["service level", "in-stock rate", "fulfillment"],
            
            # Adjust/increase
            "increase": ["raise", "boost", "uplift", "enhance"],
            "decrease": ["reduce", "lower", "cut", "minimize"],
            "adjust": ["modify", "update", "change", "adapt"],
            
            # Regional context
            "apac": ["asia pacific", "asia-pacific", "asian markets"],
            "latam": ["latin america", "south america", "latin american"],
            "north america": ["us", "usa", "canada", "north american"],
            "europe": ["european", "eu", "emea"],
            "middle east": ["gcc", "mena", "middle eastern"],
        }
        
        # Initialize LLM clients
        self.openai_client = None
        self.gemini_client = None
        self.llm_provider = None  # Track which provider is active
        
        # Try OpenAI first
        openai_api_key = os.getenv("OPENAI_API_KEY")
        if openai_api_key and OpenAI is not None:
            try:
                self.openai_client = OpenAI(api_key=openai_api_key)
                self.llm_provider = "openai"
                logger.info("✓ OpenAI client initialized (gpt-4o-mini)")
            except Exception as e:
                logger.warning(f"⚠ OpenAI initialization failed: {str(e)}")
        
        # Fall back to Google Gemini
        if not self.llm_provider:
            gemini_api_key = os.getenv("GEMINI_API_KEY")
            if gemini_api_key and genai is not None:
                try:
                    genai.configure(api_key=gemini_api_key)
                    self.gemini_client = genai.GenerativeModel('gemini-pro')
                    self.llm_provider = "gemini"
                    logger.info("✓ Google Gemini client initialized")
                except Exception as e:
                    logger.warning(f"⚠ Google Gemini initialization failed: {str(e)}")
        
        if not self.llm_provider:
            logger.info("ℹ No LLM API available; will use local template-based response")

    def _normalize_text(self, value: str) -> str:
        """Lowercase, remove punctuation, and collapse whitespace for consistent matching."""
        if not value:
            return ""
        # Remove punctuation and extra spaces
        cleaned = re.sub(r"[^\w\s]", " ", (value or "").lower())
        return re.sub(r"\s+", " ", cleaned).strip()

    def _expand_query(self, query: str) -> str:
        """Expand query with domain-specific synonyms for better semantic matching."""
        normalized = self._normalize_text(query)
        expanded_terms = []
        
        # Check for key phrases and add synonyms
        for phrase, synonyms in self.query_expansions.items():
            if phrase in normalized:
                expanded_terms.extend(synonyms)
        
        # If no expansions found, return normalized query
        if not expanded_terms:
            return normalized
        
        # Combine original with expansions
        expanded = f"{normalized} {' '.join(set(expanded_terms))}"
        logger.debug(f"Query expansion: '{normalized}' → '{expanded[:100]}...'")
        return expanded

    def _similarity_from_distance(self, distance: Any) -> float:
        """Convert ChromaDB distance metric to similarity score [0, 1]."""
        try:
            dist_float = float(distance)
            similarity = 1.0 - max(0.0, min(1.0, dist_float))
        except (ValueError, TypeError):
            similarity = 0.0
        
        return max(0.0, min(1.0, similarity))

    def _cosine_similarity(self, vector_a: List[float], vector_b: List[float]) -> float:
        """Calculate cosine similarity between two embedding vectors."""
        if not vector_a or not vector_b or len(vector_a) != len(vector_b):
            return 0.0

        dot_product = sum(a * b for a, b in zip(vector_a, vector_b))
        norm_a = math.sqrt(sum(a * a for a in vector_a))
        norm_b = math.sqrt(sum(b * b for b in vector_b))

        if not norm_a or not norm_b:
            return 0.0

        return max(0.0, min(1.0, dot_product / (norm_a * norm_b)))

    def _confidence_percentage(self, similarity: float) -> float:
        """Convert similarity score to confidence percentage."""
        try:
            sim_float = float(similarity)
        except (ValueError, TypeError):
            sim_float = 0.0
        
        sim_float = max(0.0, min(1.0, sim_float))
        return round(sim_float * 100, 2)

    def _calculate_combined_score(self, semantic_sim: float, lexical_overlap: float, 
                                  metadata_alignment: float) -> float:
        """Combine multiple scoring signals with weighted average."""
        # Weights: semantic similarity is primary, metadata and lexical are secondary
        combined = (0.70 * semantic_sim) + (0.15 * lexical_overlap) + (0.15 * metadata_alignment)
        return min(1.0, max(0.0, combined))

    def _lexical_overlap(self, normalized_query: str, text: str) -> float:
        """Calculate term overlap ratio between query and text."""
        query_terms = set(normalized_query.split())
        text_terms = set(self._normalize_text(text).split())
        
        if not query_terms or not text_terms:
            return 0.0
        
        overlap = len(query_terms.intersection(text_terms))
        return overlap / max(1, len(query_terms))

    def _metadata_alignment(self, normalized_query: str, metadata: Dict[str, Any]) -> float:
        """Score how well metadata fields match query terms."""
        # Combine key fields
        fields_text = " ".join([
            str(metadata.get('category', '')),
            str(metadata.get('region', '')),
            str(metadata.get('policy_type', '')),
            str(metadata.get('condition', '')),
            str(metadata.get('rule', '')),
            str(metadata.get('action', ''))
        ])
        
        combined_normalized = self._normalize_text(fields_text)
        if not combined_normalized:
            return 0.0
        
        # Base lexical overlap
        base_score = self._lexical_overlap(normalized_query, combined_normalized)
        
        # Bonuses for exact phrase matches
        bonuses = 0.0
        if "high variability" in normalized_query and "high variability" in combined_normalized:
            bonuses += 0.20
        if "volatile" in normalized_query and any(term in combined_normalized for term in ["volatile", "unstable", "erratic", "uncertain", "fluctuat"]):
            bonuses += 0.18
        if "unstable" in normalized_query and any(term in combined_normalized for term in ["volatile", "unstable", "erratic", "uncertain", "fluctuat"]):
            bonuses += 0.18
        if "apac" in normalized_query and "apac" in combined_normalized:
            bonuses += 0.15
        if "reorder point" in normalized_query and ("reorder point" in combined_normalized or "rop" in combined_normalized):
            bonuses += 0.15
        if "safety stock" in normalized_query and "safety stock" in combined_normalized:
            bonuses += 0.15
        
        return min(1.0, base_score + bonuses)

    def semantic_search(self, request: SearchRequest) -> List[Dict[str, Any]]:
        """Retrieve top-k most relevant documents using multi-signal ranking."""
        if not self.collection:
            logger.error("✗ ChromaDB collection not available")
            return []
        
        try:
            # Prepare query
            top_k = max(request.top_k, 8)
            normalized_query = self._normalize_text(request.query)
            expanded_query = self._expand_query(request.query)
            
            logger.debug(f"Search: normalized='{normalized_query}' → expanded='{expanded_query[:80]}...'")
            
            # Generate query embedding
            query_embedding = self.embedding_model.encode([expanded_query], normalize_embeddings=True).tolist()
            
            # Build where clause for metadata filters
            where_clause = {}
            if request.category:
                where_clause["category"] = request.category
            if request.region:
                where_clause["region"] = request.region
            if request.policy_type:
                where_clause["policy_type"] = request.policy_type
            
            logger.debug(f"Filters: {where_clause if where_clause else 'none'}")
            
            # Query ChromaDB with larger n_results to allow post-ranking
            results = self.collection.query(
                query_embeddings=query_embedding,
                n_results=max(top_k * 4, 20),  # Fetch more to re-rank
                where=where_clause if where_clause else None,
                include=['documents', 'metadatas', 'distances']
            )
            
            if not results or not results['ids'] or not results['ids'][0]:
                logger.warning(f"⚠ No results found for query: {request.query}")
                return []
            
            # Score and rank results
            documents = []
            candidate_texts = results['documents'][0]
            if candidate_texts:
                candidate_embeddings = self.embedding_model.encode(candidate_texts, normalize_embeddings=True).tolist()
            else:
                candidate_embeddings = []

            query_vector = query_embedding[0]
            for i in range(len(results['ids'][0])):
                doc_id = results['ids'][0][i]
                distance = results['distances'][0][i] if results.get('distances') else 1.0
                text = results['documents'][0][i]
                metadata = results['metadatas'][0][i]
                
                # Calculate multiple scoring signals
                semantic_similarity = self._cosine_similarity(query_vector, candidate_embeddings[i]) if candidate_embeddings else self._similarity_from_distance(distance)
                lexical_score = self._lexical_overlap(normalized_query, text)
                metadata_score = self._metadata_alignment(normalized_query, metadata)
                
                # Combine scores
                combined_score = self._calculate_combined_score(semantic_similarity, lexical_score, metadata_score)
                
                # Filter by threshold
                if combined_score < self.similarity_threshold:
                    logger.debug(f"Filtered out (score {combined_score:.3f} < {self.similarity_threshold}): {text[:60]}...")
                    continue
                
                doc = {
                    'id': doc_id,
                    'text': text,
                    'metadata': metadata,
                    'distance': distance,
                    'semantic_score': round(semantic_similarity, 4),
                    'lexical_score': round(lexical_score, 4),
                    'metadata_score': round(metadata_score, 4),
                    'similarity_score': round(combined_score, 4),
                    'confidence': self._confidence_percentage(combined_score)
                }
                documents.append(doc)
            
            if not documents and results['ids'][0]:
                logger.warning("No documents passed the threshold; returning the strongest raw candidates instead")
                fallback_candidates = []
                for i in range(len(results['ids'][0])):
                    doc_id = results['ids'][0][i]
                    distance = results['distances'][0][i] if results.get('distances') else 1.0
                    text = results['documents'][0][i]
                    metadata = results['metadatas'][0][i]
                    semantic_similarity = self._cosine_similarity(query_vector, candidate_embeddings[i]) if candidate_embeddings else self._similarity_from_distance(distance)
                    lexical_score = self._lexical_overlap(normalized_query, text)
                    metadata_score = self._metadata_alignment(normalized_query, metadata)
                    combined_score = self._calculate_combined_score(semantic_similarity, lexical_score, metadata_score)
                    fallback_candidates.append({
                        'id': doc_id,
                        'text': text,
                        'metadata': metadata,
                        'distance': distance,
                        'semantic_score': round(semantic_similarity, 4),
                        'lexical_score': round(lexical_score, 4),
                        'metadata_score': round(metadata_score, 4),
                        'similarity_score': round(combined_score, 4),
                        'confidence': self._confidence_percentage(combined_score)
                    })
                fallback_candidates.sort(key=lambda d: d['similarity_score'], reverse=True)
                documents = fallback_candidates[:top_k]

            # Sort by combined score
            documents.sort(key=lambda d: d['similarity_score'], reverse=True)
            documents = documents[:top_k]
            
            logger.info(f"✓ Found {len(documents)} relevant documents")
            for i, doc in enumerate(documents, 1):
                logger.info(f"  [{i}] {doc['metadata'].get('category', 'N/A')} | "
                           f"{doc['metadata'].get('region', 'N/A')} | "
                           f"Score: {doc['similarity_score']:.3f} ({doc['confidence']:.0f}%) | "
                           f"{doc['text'][:70]}...")
            
            return documents
            
        except Exception as e:
            logger.error(f"✗ Semantic search error: {str(e)}", exc_info=True)
            return []
    
    def generate_answer(self, query: str, context_docs: List[Dict[str, Any]]) -> RAGResponse:
        """Generate structured answer from retrieved documents using LLM or fallback."""
        if not context_docs:
            logger.warning("⚠ No context documents provided")
            return RAGResponse(
                decision_summary="No specific policy found",
                explanation="No matching rules in dataset",
                evidence=[],
                confidence=0.0
            )
        
        # Try LLM-based generation first
        if self.llm_provider:
            try:
                if self.llm_provider == "openai":
                    response = self._generate_with_openai(query, context_docs)
                elif self.llm_provider == "gemini":
                    response = self._generate_with_gemini(query, context_docs)
                else:
                    response = None
                
                if response:
                    logger.debug(f"LLM ({self.llm_provider}) response generated successfully")
                    return response
            except Exception as e:
                logger.warning(f"⚠ LLM generation failed ({self.llm_provider}): {str(e)}")
        
        # Fall back to template-based generation
        logger.debug("Using template-based fallback response")
        return self._generate_local_response(query, context_docs)
    
    def _generate_with_openai(self, query: str, context_docs: List[Dict[str, Any]]) -> RAGResponse:
        """Generate answer using OpenAI GPT with retrieved context."""
        try:
            # Format context for LLM
            context_text = self._format_context_for_llm(context_docs)
            
            # Build system and user prompts
            system_prompt = (
                "You are an inventory management expert. Use the provided context to answer the question accurately. "
                "Do not make up information. Keep responses concise and business-friendly. "
                "Do not hallucinate or use information outside the provided context."
            )
            
            user_prompt = f"""Question: {query}

Context from inventory rules:
{context_text}

Please provide your response in the following EXACT format:

DECISION: [One-sentence actionable decision or recommendation]
EXPLANATION: [2-3 sentence detailed explanation based ONLY on the retrieved rules]
CONFIDENCE: [Percentage 0-100 based on how well the rules match the question]"""
            
            logger.debug(f"Calling OpenAI GPT-4o-mini with query: {query[:80]}...")
            
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=700,
                temperature=0.2  # Low temperature for consistency
            )
            
            llm_response = response.choices[0].message.content
            logger.debug(f"OpenAI response: {llm_response[:200]}...")
            
            return self._parse_llm_response(query, llm_response, context_docs)
            
        except Exception as e:
            logger.error(f"✗ OpenAI generation error: {str(e)}")
            return None
    
    def _generate_with_gemini(self, query: str, context_docs: List[Dict[str, Any]]) -> RAGResponse:
        """Generate answer using Google Gemini with retrieved context."""
        try:
            # Format context for LLM
            context_text = self._format_context_for_llm(context_docs)
            
            # Build prompt
            prompt = f"""You are an inventory management expert. Use ONLY the provided context to answer questions accurately.

Question: {query}

Retrieved Context:
{context_text}

Respond in EXACTLY this format:

DECISION: [One-sentence actionable decision]
EXPLANATION: [2-3 sentence explanation using only the provided rules]
CONFIDENCE: [Percentage 0-100 based on context match quality]

Rules:
- Do NOT make up information
- Do NOT use knowledge outside the provided context
- Keep language concise and business-friendly
- Base confidence on how well the rules address the question"""
            
            logger.debug(f"Calling Google Gemini with query: {query[:80]}...")
            
            response = self.gemini_client.generate_content(prompt)
            llm_response = response.text
            logger.debug(f"Gemini response: {llm_response[:200]}...")
            
            return self._parse_llm_response(query, llm_response, context_docs)
            
        except Exception as e:
            logger.error(f"✗ Google Gemini generation error: {str(e)}")
            return None
    
    def _format_context_for_llm(self, context_docs: List[Dict[str, Any]]) -> str:
        """Format retrieved documents as context for LLM."""
        context_parts = []
        
        for i, doc in enumerate(context_docs[:5], 1):  # Top 5 docs
            metadata = doc.get('metadata', {})
            text = doc.get('text', '')
            confidence = doc.get('confidence', 0)
            
            part = f"""[Document {i}]
Rule/Policy: {metadata.get('rule', text[:200])}
Category: {metadata.get('category', 'N/A')}
Region: {metadata.get('region', 'General')}
Condition: {metadata.get('condition', 'N/A')}
Recommended Action: {metadata.get('action', 'N/A')}
Source: {metadata.get('source', 'Internal Policy')}
Confidence: {confidence:.1f}%"""
            
            context_parts.append(part)
        
        return "\n\n".join(context_parts)
    
    def _parse_llm_response(self, query: str, llm_response: str, context_docs: List[Dict[str, Any]]) -> RAGResponse:
        """Parse structured LLM response into RAGResponse format."""
        try:
            decision_summary = ""
            explanation = ""
            llm_confidence = None
            
            # Parse response sections
            lines = llm_response.split('\n')
            for line in lines:
                line = line.strip()
                
                if line.startswith("DECISION:"):
                    decision_summary = line.replace("DECISION:", "").strip()
                elif line.startswith("EXPLANATION:"):
                    explanation = line.replace("EXPLANATION:", "").strip()
                elif line.startswith("CONFIDENCE:"):
                    confidence_str = line.replace("CONFIDENCE:", "").strip()
                    # Extract numeric value
                    confidence_str = confidence_str.replace("%", "").strip()
                    try:
                        llm_confidence = float(confidence_str)
                    except ValueError:
                        llm_confidence = None
            
            # Extract evidence from top documents
            evidence = []
            for doc in context_docs[:3]:
                metadata = doc.get('metadata', {})
                evidence.append(Evidence(
                    rule=metadata.get('rule', doc.get('text', '')[:150]),
                    source=metadata.get('source', 'Unknown'),
                    category=metadata.get('category', 'Unknown'),
                    confidence=doc.get('confidence', 0)
                ))
            
            # Use best doc confidence or LLM confidence
            final_confidence = llm_confidence if llm_confidence is not None else context_docs[0].get('confidence', 0)
            final_confidence = max(0.0, min(100.0, final_confidence))
            
            # Ensure fields have fallback values
            if not decision_summary:
                decision_summary = f"Apply policy from {context_docs[0]['metadata'].get('category', 'matched rules')}"
            if not explanation:
                explanation = f"Based on retrieved policies matching: {query}"
            
            logger.debug(f"Parsed LLM response: confidence={final_confidence}%, decision={decision_summary[:60]}...")
            
            return RAGResponse(
                decision_summary=decision_summary,
                explanation=explanation,
                evidence=evidence,
                confidence=final_confidence
            )
            
        except Exception as e:
            logger.error(f"✗ Error parsing LLM response: {str(e)}")
            # Return best-effort response
            return RAGResponse(
                decision_summary=f"Policy found for: {query[:50]}",
                explanation="Could not parse full LLM response; using document-based summary",
                evidence=[Evidence(
                    rule=context_docs[0]['metadata'].get('rule', context_docs[0].get('text', '')[:150]),
                    source=context_docs[0]['metadata'].get('source', 'Unknown'),
                    category=context_docs[0]['metadata'].get('category', 'Unknown'),
                    confidence=context_docs[0].get('confidence', 0)
                )],
                confidence=context_docs[0].get('confidence', 0)
            )
    
    def _generate_local_response(self, query: str, context_docs: List[Dict[str, Any]]) -> RAGResponse:
        """Generate response using template-based logic (fallback when LLM unavailable)."""
        if not context_docs:
            return RAGResponse(
                decision_summary="No matching policy found",
                explanation="No matching rules in dataset",
                evidence=[],
                confidence=0.0
            )
        
        best_doc = context_docs[0]
        metadata = best_doc['metadata']
        
        # Extract components with safe defaults
        rule = metadata.get('rule', 'Apply the matched policy')
        action = metadata.get('action', rule)
        condition = metadata.get('condition', 'current inventory conditions')
        category = metadata.get('category', 'Policy')
        region = metadata.get('region', 'General')
        source = metadata.get('source', 'Internal Policy')
        
        # Build response with business-friendly language
        decision_summary = f"{action}"
        
        if condition and condition.lower() != "n/a":
            decision_summary += f" (when {condition.lower()})"
        
        explanation = (
            f"Based on the inventory rule for {category.lower()} in {region}, "
            f"the recommended action is: {action}. "
        )
        
        if condition and condition.lower() != "n/a":
            explanation += f"This applies {condition.lower()}. "
        
        explanation += f"[Source: {source}]"
        
        # Build evidence from top 3 documents
        evidence = []
        for doc in context_docs[:3]:
            doc_metadata = doc.get('metadata', {})
            evidence.append(Evidence(
                rule=doc_metadata.get('rule', doc.get('text', '')[:150]),
                source=doc_metadata.get('source', 'Unknown'),
                category=doc_metadata.get('category', 'Unknown'),
                confidence=doc.get('confidence', 0)
            ))
        
        # Calculate combined confidence from top documents
        avg_confidence = sum(doc.get('confidence', 0) for doc in context_docs[:3]) / len(context_docs[:3])
        avg_confidence = max(0.0, min(100.0, avg_confidence))
        
        logger.debug(f"Local response: confidence={avg_confidence}%, decision={decision_summary[:60]}..., "
                    f"using {len(evidence)} evidence items")
        
        return RAGResponse(
            decision_summary=decision_summary,
            explanation=explanation,
            evidence=evidence,
            confidence=avg_confidence
        )
    
    def ask(self, query: str, top_k: int = 5, category: str = None, 
            region: str = None, policy_type: str = None) -> RAGResponse:
        """Main method to ask questions and get grounded answers."""
        logger.info(f"\n{'='*60}")
        logger.info(f"Question: {query}")
        logger.info(f"Filters: category={category}, region={region}, policy_type={policy_type}")
        top_k = max(top_k, 8)
        
        search_request = SearchRequest(
            query=query,
            top_k=top_k,
            category=category,
            region=region,
            policy_type=policy_type
        )
        
        # Retrieve documents
        context_docs = self.semantic_search(search_request)
        
        # Generate answer
        response = self.generate_answer(query, context_docs)
        
        logger.info(f"\nAnswer confidence: {response.confidence}%")
        logger.info(f"Decision: {response.decision_summary[:80]}...")
        logger.info(f"{'='*60}\n")
        
        return response
    
    def search(self, query: str, top_k: int = 5, category: str = None, 
               region: str = None, policy_type: str = None) -> List[Dict[str, Any]]:
        """Search for relevant documents only (without answer generation)."""
        top_k = max(top_k, 8)
        search_request = SearchRequest(
            query=query,
            top_k=top_k,
            category=category,
            region=region,
            policy_type=policy_type
        )
        
        return self.semantic_search(search_request)
