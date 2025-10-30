"""Text processing utilities."""

import re
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

import nltk
from nltk.corpus import stopwords
from nltk.sentiment import SentimentIntensityAnalyzer
from nltk.tokenize import word_tokenize, sent_tokenize
from textstat import flesch_reading_ease, flesch_kincaid_grade

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')

try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords')

try:
    nltk.data.find('vader_lexicon')
except LookupError:
    nltk.download('vader_lexicon')


class TextProcessor:
    """Text processing utilities for content analysis."""
    
    def __init__(self):
        self.stop_words = set(stopwords.words('english'))
        self.sentiment_analyzer = SentimentIntensityAnalyzer()
    
    def analyze_text(self, text: str) -> Dict[str, Any]:
        """Comprehensive text analysis."""
        if not text or not text.strip():
            return {"error": "Empty text provided"}
        
        try:
            # Basic statistics
            stats = self._get_basic_stats(text)
            
            # Sentiment analysis
            sentiment = self._analyze_sentiment(text)
            
            # Keyword extraction
            keywords = self._extract_keywords(text)
            
            # Topic analysis
            topics = self._extract_topics(text)
            
            # Readability analysis
            readability = self._analyze_readability(text)
            
            # Language features
            language_features = self._analyze_language_features(text)
            
            return {
                "basic_stats": stats,
                "sentiment": sentiment,
                "keywords": keywords,
                "topics": topics,
                "readability": readability,
                "language_features": language_features
            }
            
        except Exception as e:
            return {"error": f"Text analysis failed: {str(e)}"}
    
    def _get_basic_stats(self, text: str) -> Dict[str, Any]:
        """Get basic text statistics."""
        words = word_tokenize(text.lower())
        sentences = sent_tokenize(text)
        
        # Remove punctuation and stopwords for word analysis
        words_clean = [word for word in words if word.isalpha() and word not in self.stop_words]
        
        return {
            "total_characters": len(text),
            "total_words": len(words),
            "unique_words": len(set(words)),
            "total_sentences": len(sentences),
            "average_words_per_sentence": len(words) / len(sentences) if sentences else 0,
            "average_word_length": sum(len(word) for word in words) / len(words) if words else 0,
            "clean_words": len(words_clean),
            "unique_clean_words": len(set(words_clean))
        }
    
    def _analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """Analyze text sentiment."""
        try:
            scores = self.sentiment_analyzer.polarity_scores(text)
            
            # Determine overall sentiment
            if scores['compound'] >= 0.05:
                sentiment_label = 'positive'
            elif scores['compound'] <= -0.05:
                sentiment_label = 'negative'
            else:
                sentiment_label = 'neutral'
            
            return {
                "compound": scores['compound'],
                "positive": scores['pos'],
                "negative": scores['neg'],
                "neutral": scores['neu'],
                "label": sentiment_label
            }
            
        except Exception as e:
            return {"error": f"Sentiment analysis failed: {str(e)}"}
    
    def _extract_keywords(self, text: str, top_n: int = 10) -> List[Dict[str, Any]]:
        """Extract top keywords from text."""
        try:
            words = word_tokenize(text.lower())
            words_clean = [word for word in words if word.isalpha() and word not in self.stop_words and len(word) > 2]
            
            word_freq = Counter(words_clean)
            top_words = word_freq.most_common(top_n)
            
            return [
                {"word": word, "frequency": freq, "percentage": (freq / len(words_clean)) * 100}
                for word, freq in top_words
            ]
            
        except Exception as e:
            return [{"error": f"Keyword extraction failed: {str(e)}"}]
    
    def _extract_topics(self, text: str) -> List[str]:
        """Extract potential topics from text."""
        try:
            # Simple topic extraction based on frequent words and phrases
            words = word_tokenize(text.lower())
            words_clean = [word for word in words if word.isalpha() and word not in self.stop_words and len(word) > 3]
            
            # Get most frequent words as potential topics
            word_freq = Counter(words_clean)
            topics = [word for word, freq in word_freq.most_common(5) if freq > 1]
            
            # Add bigrams as potential topics
            bigrams = self._extract_bigrams(text)
            topics.extend(bigrams[:3])
            
            return topics[:8]  # Limit to 8 topics
            
        except Exception as e:
            return [f"Topic extraction failed: {str(e)}"]
    
    def _extract_bigrams(self, text: str) -> List[str]:
        """Extract meaningful bigrams from text."""
        try:
            words = word_tokenize(text.lower())
            words_clean = [word for word in words if word.isalpha() and word not in self.stop_words]
            
            bigrams = []
            for i in range(len(words_clean) - 1):
                bigram = f"{words_clean[i]} {words_clean[i+1]}"
                bigrams.append(bigram)
            
            bigram_freq = Counter(bigrams)
            return [bigram for bigram, freq in bigram_freq.most_common(5) if freq > 1]
            
        except Exception as e:
            return []
    
    def _analyze_readability(self, text: str) -> Dict[str, Any]:
        """Analyze text readability."""
        try:
            return {
                "flesch_reading_ease": flesch_reading_ease(text),
                "flesch_kincaid_grade": flesch_kincaid_grade(text),
                "reading_level": self._get_reading_level(flesch_reading_ease(text))
            }
        except Exception as e:
            return {"error": f"Readability analysis failed: {str(e)}"}
    
    def _get_reading_level(self, flesch_score: float) -> str:
        """Get reading level based on Flesch score."""
        if flesch_score >= 90:
            return "Very Easy"
        elif flesch_score >= 80:
            return "Easy"
        elif flesch_score >= 70:
            return "Fairly Easy"
        elif flesch_score >= 60:
            return "Standard"
        elif flesch_score >= 50:
            return "Fairly Difficult"
        elif flesch_score >= 30:
            return "Difficult"
        else:
            return "Very Difficult"
    
    def _analyze_language_features(self, text: str) -> Dict[str, Any]:
        """Analyze language features."""
        try:
            words = word_tokenize(text.lower())
            sentences = sent_tokenize(text)
            
            # Count different types of words
            nouns = self._count_pos_tags(words, ['NN', 'NNS', 'NNP', 'NNPS'])
            verbs = self._count_pos_tags(words, ['VB', 'VBD', 'VBG', 'VBN', 'VBP', 'VBZ'])
            adjectives = self._count_pos_tags(words, ['JJ', 'JJR', 'JJS'])
            adverbs = self._count_pos_tags(words, ['RB', 'RBR', 'RBS'])
            
            # Count punctuation
            punctuation_count = len(re.findall(r'[^\w\s]', text))
            
            # Count questions and exclamations
            question_count = text.count('?')
            exclamation_count = text.count('!')
            
            return {
                "nouns": nouns,
                "verbs": verbs,
                "adjectives": adjectives,
                "adverbs": adverbs,
                "punctuation_count": punctuation_count,
                "question_count": question_count,
                "exclamation_count": exclamation_count,
                "question_ratio": question_count / len(sentences) if sentences else 0,
                "exclamation_ratio": exclamation_count / len(sentences) if sentences else 0
            }
            
        except Exception as e:
            return {"error": f"Language feature analysis failed: {str(e)}"}
    
    def _count_pos_tags(self, words: List[str], tags: List[str]) -> int:
        """Count words with specific POS tags."""
        try:
            pos_tags = nltk.pos_tag(words)
            return sum(1 for word, tag in pos_tags if tag in tags)
        except Exception:
            return 0
    
    def summarize_text(self, text: str, max_length: int = 200) -> str:
        """Generate a simple extractive summary."""
        try:
            if not text or len(text) <= max_length:
                return text
            
            sentences = sent_tokenize(text)
            if len(sentences) <= 2:
                return text
            
            # Score sentences based on word frequency
            words = word_tokenize(text.lower())
            words_clean = [word for word in words if word.isalpha() and word not in self.stop_words]
            word_freq = Counter(words_clean)
            
            sentence_scores = []
            for sentence in sentences:
                sentence_words = word_tokenize(sentence.lower())
                sentence_words_clean = [word for word in sentence_words if word.isalpha() and word not in self.stop_words]
                score = sum(word_freq.get(word, 0) for word in sentence_words_clean)
                sentence_scores.append((sentence, score))
            
            # Sort by score and take top sentences
            sentence_scores.sort(key=lambda x: x[1], reverse=True)
            top_sentences = sentence_scores[:max(2, len(sentences) // 2)]
            
            # Sort by original order
            top_sentences.sort(key=lambda x: sentences.index(x[0]))
            
            summary = ' '.join(sentence for sentence, score in top_sentences)
            
            # Truncate if still too long
            if len(summary) > max_length:
                summary = summary[:max_length].rsplit(' ', 1)[0] + '...'
            
            return summary
            
        except Exception as e:
            return f"Summary generation failed: {str(e)}"
    
    def extract_insights(self, text: str) -> Dict[str, Any]:
        """Extract insights from text."""
        try:
            analysis = self.analyze_text(text)
            
            insights = {
                "content_type": self._determine_content_type(text),
                "engagement_potential": self._assess_engagement_potential(analysis),
                "key_themes": analysis.get("topics", [])[:5],
                "sentiment_summary": analysis.get("sentiment", {}).get("label", "unknown"),
                "complexity_level": analysis.get("readability", {}).get("reading_level", "unknown"),
                "word_diversity": self._calculate_word_diversity(analysis),
                "call_to_action_present": self._detect_call_to_action(text)
            }
            
            return insights
            
        except Exception as e:
            return {"error": f"Insight extraction failed: {str(e)}"}
    
    def _determine_content_type(self, text: str) -> str:
        """Determine the type of content."""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['tutorial', 'how to', 'guide', 'step by step']):
            return "tutorial"
        elif any(word in text_lower for word in ['news', 'breaking', 'update', 'announcement']):
            return "news"
        elif any(word in text_lower for word in ['story', 'experience', 'journey', 'personal']):
            return "story"
        elif any(word in text_lower for word in ['tip', 'advice', 'recommendation', 'suggestion']):
            return "advice"
        elif any(word in text_lower for word in ['question', '?', 'what do you think', 'your opinion']):
            return "question"
        else:
            return "general"
    
    def _assess_engagement_potential(self, analysis: Dict[str, Any]) -> str:
        """Assess the engagement potential of the content."""
        try:
            sentiment = analysis.get("sentiment", {})
            language_features = analysis.get("language_features", {})
            basic_stats = analysis.get("basic_stats", {})
            
            score = 0
            
            # Sentiment scoring
            compound = sentiment.get("compound", 0)
            if compound > 0.1:
                score += 2
            elif compound < -0.1:
                score += 1
            
            # Question and exclamation scoring
            question_ratio = language_features.get("question_ratio", 0)
            exclamation_ratio = language_features.get("exclamation_ratio", 0)
            score += min(2, question_ratio * 10)
            score += min(2, exclamation_ratio * 10)
            
            # Length scoring (optimal length for engagement)
            word_count = basic_stats.get("total_words", 0)
            if 50 <= word_count <= 200:
                score += 2
            elif 20 <= word_count <= 300:
                score += 1
            
            # Determine engagement level
            if score >= 5:
                return "high"
            elif score >= 3:
                return "medium"
            else:
                return "low"
                
        except Exception:
            return "unknown"
    
    def _calculate_word_diversity(self, analysis: Dict[str, Any]) -> float:
        """Calculate word diversity ratio."""
        try:
            basic_stats = analysis.get("basic_stats", {})
            total_words = basic_stats.get("total_words", 1)
            unique_words = basic_stats.get("unique_words", 1)
            
            return unique_words / total_words
            
        except Exception:
            return 0.0
    
    def _detect_call_to_action(self, text: str) -> bool:
        """Detect if text contains a call to action."""
        cta_patterns = [
            r'\b(like|share|comment|follow|subscribe|click|visit|learn more|read more|check out|try|download|sign up|join|register)\b',
            r'\b(what do you think|your thoughts|let me know|tell me|share your|comment below)\b',
            r'\b(don\'t forget|remember to|make sure to|be sure to)\b'
        ]
        
        text_lower = text.lower()
        return any(re.search(pattern, text_lower) for pattern in cta_patterns)
