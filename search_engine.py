"""
Search Engine implementation for the User Data Management system.
Provides full-text search capabilities with relevance scoring and filtering.
"""

import re
import math
from typing import List, Dict, Any, Optional, Set
from collections import Counter
import logging

from data_models import DataEntry, DataType, SearchResult
from knowledge_base import KnowledgeBase


class SearchEngine:
    """
    Search engine with full-text search and relevance scoring capabilities.
    Supports Vietnamese text and various filtering options.
    """
    
    def __init__(self, knowledge_base: KnowledgeBase):
        """
        Initialize search engine with knowledge base.
        
        Args:
            knowledge_base: KnowledgeBase instance for data retrieval
        """
        self.knowledge_base = knowledge_base
        self._stop_words = self._get_vietnamese_stop_words()
    
    def _get_vietnamese_stop_words(self) -> Set[str]:
        """
        Get Vietnamese stop words for filtering.
        
        Returns:
            Set[str]: Set of Vietnamese stop words
        """
        return {
            # Vietnamese stop words - only very common ones to avoid over-filtering
            'và', 'của', 'có', 'là', 'được', 'một', 'này', 'đó', 'các', 'cho',
            'với', 'từ', 'trong', 'trên', 'dưới', 'về', 'sau', 'trước', 'khi',
            'nếu', 'thì', 'sẽ', 'đã', 'đang', 'rất', 'nhiều', 'ít', 'tôi', 'tên',
            # English stop words - only very common ones
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to',
            'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be',
            'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did',
            'will', 'would', 'could', 'should', 'may', 'might', 'must',
            'this', 'that', 'these', 'those'
        }
    
    def _tokenize(self, text: str) -> List[str]:
        """
        Tokenize text into words, handling Vietnamese text.
        
        Args:
            text: Text to tokenize
            
        Returns:
            List[str]: List of tokens
        """
        if not text:
            return []
        
        # Convert to lowercase
        text = text.lower()
        
        # Remove punctuation and split on whitespace
        # Keep Vietnamese characters and basic alphanumeric
        text = re.sub(r'[^\w\sàáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]', ' ', text)
        
        # Split and filter
        tokens = text.split()
        
        # Remove stop words and short tokens
        filtered_tokens = [
            token for token in tokens 
            if len(token) > 1 and token not in self._stop_words  # Changed from > 2 to > 1
        ]
        
        return filtered_tokens
    
    def _calculate_tf_idf(self, query_tokens: List[str], entries: List[DataEntry]) -> Dict[str, Dict[str, float]]:
        """
        Calculate TF-IDF scores for query tokens across entries.
        
        Args:
            query_tokens: List of query tokens
            entries: List of data entries to score
            
        Returns:
            Dict[str, Dict[str, float]]: TF-IDF scores by entry_id and token
        """
        if not query_tokens or not entries:
            return {}
        
        # Calculate document frequency for each token
        doc_freq = Counter()
        entry_tokens = {}
        
        for entry in entries:
            tokens = self._tokenize(entry.content)
            entry_tokens[entry.id] = tokens
            
            # Count unique tokens in this document
            unique_tokens = set(tokens)
            for token in query_tokens:
                if token in unique_tokens:
                    doc_freq[token] += 1
        
        total_docs = len(entries)
        tf_idf_scores = {}
        
        # Calculate TF-IDF for each entry
        for entry in entries:
            tokens = entry_tokens[entry.id]
            token_count = Counter(tokens)
            total_tokens = len(tokens)
            
            tf_idf_scores[entry.id] = {}
            
            for token in query_tokens:
                # Term frequency
                tf = token_count[token] / total_tokens if total_tokens > 0 else 0
                
                # Inverse document frequency
                idf = math.log(total_docs / (doc_freq[token] + 1)) if doc_freq[token] > 0 else 0
                
                # TF-IDF score
                tf_idf_scores[entry.id][token] = tf * idf
        
        return tf_idf_scores
    
    def _calculate_field_matches(self, query_tokens: List[str], entry: DataEntry) -> List[str]:
        """
        Identify which fields contain matches for the query.
        
        Args:
            query_tokens: List of query tokens
            entry: Data entry to check
            
        Returns:
            List[str]: List of field names that contain matches
        """
        matched_fields = []
        
        # Check content
        content_tokens = self._tokenize(entry.content)
        if any(token in content_tokens for token in query_tokens):
            matched_fields.append('content')
        
        # Check tags
        tag_tokens = []
        for tag in entry.tags:
            tag_tokens.extend(self._tokenize(tag))
        
        if any(token in tag_tokens for token in query_tokens):
            matched_fields.append('tags')
        
        # Check metadata
        metadata_text = ' '.join(str(value) for value in entry.metadata.values())
        metadata_tokens = self._tokenize(metadata_text)
        
        if any(token in metadata_tokens for token in query_tokens):
            matched_fields.append('metadata')
        
        return matched_fields
    
    def _apply_filters(self, entries: List[DataEntry], filters: Optional[Dict[str, Any]]) -> List[DataEntry]:
        """
        Apply filters to the list of entries.
        
        Args:
            entries: List of entries to filter
            filters: Dictionary of filters to apply
            
        Returns:
            List[DataEntry]: Filtered list of entries
        """
        if not filters:
            return entries
        
        filtered_entries = []
        
        for entry in entries:
            # Filter by data type
            if 'data_type' in filters:
                expected_type = filters['data_type']
                if isinstance(expected_type, str):
                    expected_type = DataType(expected_type)
                if entry.data_type != expected_type:
                    continue
            
            # Filter by tags
            if 'tags' in filters:
                required_tags = filters['tags']
                if isinstance(required_tags, str):
                    required_tags = [required_tags]
                
                if not all(tag in entry.tags for tag in required_tags):
                    continue
            
            # Filter by date range
            if 'created_after' in filters:
                if entry.created_at < filters['created_after']:
                    continue
            
            if 'created_before' in filters:
                if entry.created_at > filters['created_before']:
                    continue
            
            # Filter by encryption status
            if 'is_encrypted' in filters:
                if entry.is_encrypted != filters['is_encrypted']:
                    continue
            
            # Filter by content length
            if 'min_length' in filters:
                if len(entry.content) < filters['min_length']:
                    continue
            
            if 'max_length' in filters:
                if len(entry.content) > filters['max_length']:
                    continue
            
            filtered_entries.append(entry)
        
        return filtered_entries
    
    async def search(self, query: str, filters: Optional[Dict[str, Any]] = None) -> List[SearchResult]:
        """
        Perform full-text search with relevance scoring.
        
        Args:
            query: Search query string
            filters: Optional filters to apply
            
        Returns:
            List[SearchResult]: List of search results sorted by relevance
        """
        try:
            if not query or not query.strip():
                return []
            
            # Get all entries from knowledge base - use a broader search approach
            all_entries = await self.knowledge_base.search_entries(query, None)  # Don't apply filters in KB search
            
            # If no results from indexed search, try full text search on all entries
            if not all_entries:
                all_entries = []
                query_lower = query.lower()
                for entry in self.knowledge_base._entries_cache.values():
                    if query_lower in entry.content.lower():
                        all_entries.append(entry)
            
            if not all_entries:
                return []
            
            # Apply additional filters
            filtered_entries = self._apply_filters(all_entries, filters)
            
            if not filtered_entries:
                return []
            
            # Tokenize query
            query_tokens = self._tokenize(query)
            
            if not query_tokens:
                # If no valid tokens, return entries with zero relevance
                return [
                    SearchResult(
                        entry=entry,
                        relevance_score=0.0,
                        matched_fields=[]
                    )
                    for entry in filtered_entries
                ]
            

            
            # Create search results with improved scoring
            search_results = []
            
            for entry in filtered_entries:
                # Calculate relevance score using multiple factors
                relevance_score = 0.0
                
                # Find matched fields
                matched_fields = self._calculate_field_matches(query_tokens, entry)
                
                # Score based on token matches in content
                content_tokens = self._tokenize(entry.content)
                content_token_set = set(content_tokens)
                query_token_set = set(query_tokens)
                
                # Calculate match ratio
                matches = len(query_token_set.intersection(content_token_set))
                if matches > 0:
                    match_ratio = matches / len(query_token_set)
                    relevance_score += match_ratio * 0.7  # Base score from token matches
                
                # Boost for exact phrase matches
                if query.lower() in entry.content.lower():
                    relevance_score += 0.3
                
                # Boost for multiple field matches
                if len(matched_fields) > 1:
                    relevance_score += 0.1
                
                # Ensure score is within valid range
                relevance_score = max(0.0, min(relevance_score, 1.0))
                
                search_result = SearchResult(
                    entry=entry,
                    relevance_score=relevance_score,
                    matched_fields=matched_fields
                )
                
                search_results.append(search_result)
            
            # Rank results
            ranked_results = self.rank_results(search_results, query)
            
            logging.info(f"Search for '{query}' returned {len(ranked_results)} results")
            return ranked_results
            
        except Exception as e:
            logging.error(f"Search failed for query '{query}': {e}")
            return []
    
    def rank_results(self, results: List[SearchResult], query: str) -> List[SearchResult]:
        """
        Rank search results by relevance score and other factors.
        
        Args:
            results: List of search results to rank
            query: Original search query
            
        Returns:
            List[SearchResult]: Ranked list of search results
        """
        try:
            if not results:
                return []
            
            query_tokens = self._tokenize(query)
            
            # Apply additional ranking factors
            for result in results:
                entry = result.entry
                base_score = result.relevance_score
                
                # Boost score based on various factors
                boost_factor = 1.0
                
                # Boost if query appears as exact phrase in content
                if query.lower() in entry.content.lower():
                    boost_factor *= 1.5
                
                # Boost based on data type relevance
                if entry.data_type == DataType.PERSONAL_INFO:
                    boost_factor *= 1.2
                elif entry.data_type == DataType.CONTACT:
                    boost_factor *= 1.1
                
                # Boost if multiple fields match
                if len(result.matched_fields) > 1:
                    boost_factor *= 1.3
                
                # Boost recent entries slightly
                from datetime import datetime
                days_old = (datetime.now() - entry.updated_at).days
                if days_old < 7:
                    boost_factor *= 1.1
                
                # Boost entries with tags
                if entry.tags:
                    boost_factor *= 1.05
                
                # Apply boost and ensure score stays within 0-1 range
                result.relevance_score = min(base_score * boost_factor, 1.0)
            
            # Sort by relevance score (descending) and then by update time (descending)
            ranked_results = sorted(
                results,
                key=lambda r: (r.relevance_score, r.entry.updated_at),
                reverse=True
            )
            
            return ranked_results
            
        except Exception as e:
            logging.error(f"Ranking failed: {e}")
            # Return original results if ranking fails
            return sorted(results, key=lambda r: r.relevance_score, reverse=True)
    
    async def search_by_type(self, data_type: DataType, limit: Optional[int] = None) -> List[DataEntry]:
        """
        Search entries by data type.
        
        Args:
            data_type: Type of data to search for
            limit: Optional limit on number of results
            
        Returns:
            List[DataEntry]: List of entries of the specified type
        """
        try:
            # Get all entries and filter by type
            all_entries = list(self.knowledge_base._entries_cache.values())
            matching_entries = [entry for entry in all_entries if entry.data_type == data_type]
            
            # Sort by update time (most recent first)
            matching_entries.sort(key=lambda e: e.updated_at, reverse=True)
            
            if limit:
                matching_entries = matching_entries[:limit]
            
            return matching_entries
            
        except Exception as e:
            logging.error(f"Search by type failed: {e}")
            return []
    
    async def search_by_tags(self, tags: List[str], match_all: bool = True) -> List[DataEntry]:
        """
        Search entries by tags.
        
        Args:
            tags: List of tags to search for
            match_all: If True, entry must have all tags; if False, any tag matches
            
        Returns:
            List[DataEntry]: List of entries matching the tag criteria
        """
        try:
            if not tags:
                return []
            
            # Get all entries
            all_entries = list(self.knowledge_base._entries_cache.values())
            matching_entries = []
            
            for entry in all_entries:
                if match_all:
                    # Entry must have all specified tags
                    if all(tag in entry.tags for tag in tags):
                        matching_entries.append(entry)
                else:
                    # Entry must have at least one specified tag
                    if any(tag in entry.tags for tag in tags):
                        matching_entries.append(entry)
            
            # Sort by update time (most recent first)
            matching_entries.sort(key=lambda e: e.updated_at, reverse=True)
            
            return matching_entries
            
        except Exception as e:
            logging.error(f"Search by tags failed: {e}")
            return []
    
    def get_search_suggestions(self, partial_query: str, limit: int = 5) -> List[str]:
        """
        Get search suggestions based on partial query.
        
        Args:
            partial_query: Partial search query
            limit: Maximum number of suggestions
            
        Returns:
            List[str]: List of search suggestions
        """
        try:
            if not partial_query or len(partial_query) < 2:
                return []
            
            suggestions = set()
            partial_lower = partial_query.lower()
            
            # Get suggestions from indexed words
            for word in self.knowledge_base._index_cache.keys():
                if word.startswith(partial_lower) and len(word) > len(partial_lower):
                    suggestions.add(word)
            
            # Get suggestions from entry content
            for entry in self.knowledge_base._entries_cache.values():
                tokens = self._tokenize(entry.content)
                for token in tokens:
                    if token.startswith(partial_lower) and len(token) > len(partial_lower):
                        suggestions.add(token)
            
            # Get suggestions from tags
            for entry in self.knowledge_base._entries_cache.values():
                for tag in entry.tags:
                    tag_lower = tag.lower()
                    if tag_lower.startswith(partial_lower) and len(tag_lower) > len(partial_lower):
                        suggestions.add(tag_lower)
            
            # Return top suggestions
            return sorted(list(suggestions))[:limit]
            
        except Exception as e:
            logging.error(f"Get suggestions failed: {e}")
            return []