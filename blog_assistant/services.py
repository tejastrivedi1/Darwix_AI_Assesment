import os
import re
import hashlib
import sqlite3
import numpy as np
from typing import Dict, List, Tuple
from pathlib import Path

import openai
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from loguru import logger

class BlogAssistantService:
    def __init__(self):
        self.embedder = SentenceTransformer('all-MiniLM-L6-v2')
        self.openai_client = openai.OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
        self.title_corpus_path = Path(__file__).parent / 'data' / 'title_corpus.db'
        
        # Initialize corpus if not exists
        self._ensure_corpus_exists()
    
    def _ensure_corpus_exists(self):
        """Create title corpus database if it doesn't exist."""
        if not self.title_corpus_path.exists():
            self._create_sample_corpus()
    
    def _create_sample_corpus(self):
        """Create a sample title corpus for demonstration."""
        self.title_corpus_path.parent.mkdir(exist_ok=True)
        
        sample_titles = [
            "10 Essential Python Tips Every Developer Should Know",
            "The Complete Guide to Django REST Framework",
            "How to Build Scalable Microservices with Docker",
            "Machine Learning Best Practices for Production",
            "Async Programming in Python: A Comprehensive Guide",
            # Add more sample titles...
        ]
        
        conn = sqlite3.connect(self.title_corpus_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE titles (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                category TEXT,
                engagement_score REAL,
                embedding BLOB
            )
        ''')
        
        # Generate embeddings for sample titles
        embeddings = self.embedder.encode(sample_titles)
        
        for title, embedding in zip(sample_titles, embeddings):
            cursor.execute(
                'INSERT INTO titles (title, category, engagement_score, embedding) VALUES (?, ?, ?, ?)',
                (title, 'tech', 0.8, embedding.tobytes())
            )
        
        conn.commit()
        conn.close()
    
    def extract_keywords(self, text: str) -> List[str]:
        """Extract keywords from markdown text."""
        # Remove markdown syntax
        clean_text = re.sub(r'[#*`_\[\]()]', '', text)
        
        # Simple keyword extraction (in production, use more sophisticated methods)
        words = re.findall(r'\b[a-zA-Z]{4,}\b', clean_text.lower())
        
        # Filter common words and return top keywords
        stop_words = {'that', 'this', 'with', 'from', 'they', 'have', 'will', 'been', 'their'}
        keywords = [w for w in set(words) if w not in stop_words]
        
        return keywords[:5]  # Return top 5 keywords
    
    def find_similar_titles(self, content: str, top_k: int = 10) -> List[Tuple[str, float]]:
        """Find similar titles from corpus using semantic similarity."""
        # Embed the content
        content_embedding = self.embedder.encode([content])
        
        # Query corpus
        conn = sqlite3.connect(self.title_corpus_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT title, embedding FROM titles')
        rows = cursor.fetchall()
        conn.close()
        
        similarities = []
        for title, embedding_bytes in rows:
            # Convert bytes back to numpy array
            corpus_embedding = np.frombuffer(embedding_bytes, dtype=np.float32).reshape(1, -1)
            
            # Calculate similarity
            similarity = cosine_similarity(content_embedding, corpus_embedding)[0][0]
            similarities.append((title, similarity))
        
        # Sort by similarity and return top k
        similarities.sort(key=lambda x: x[1], reverse=True)
        return similarities[:top_k]
    
    def generate_title_suggestions(self, content: str, tone: str = 'formal', similar_titles: List[str] = None) -> List[str]:
        """Generate title suggestions using GPT."""
        tone_prompts = {
            'formal': "professional and informative",
            'casual': "conversational and approachable", 
            'clickbait': "attention-grabbing and compelling"
        }
        
        tone_description = tone_prompts.get(tone, 'professional and informative')
        
        similar_context = ""
        if similar_titles:
            similar_context = f"\n\nHere are some similar successful titles for reference:\n" + \
                            "\n".join(f"- {title}" for title in similar_titles[:3])
        
        prompt = f"""Generate 3 unique, {tone_description} blog post titles for the following content. Each title should be under 60 characters and optimized for SEO.

Content:
{content[:1000]}...{similar_context}

Requirements:
- Under 60 characters each
- {tone_description} tone
- SEO-optimized
- Unique and engaging
- Don't start with common words like "The", "A", "An"

Provide only the 3 titles, one per line:"""

        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=150,
                temperature=0.7
            )
            
            titles = response.choices.message.content.strip().split('\n')
            titles = [t.strip('- ').strip() for t in titles if t.strip()]
            
            return titles[:3]  # Ensure we return exactly 3
            
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            # Fallback titles
            return [
                "Key Insights from Your Content Analysis",
                "Essential Guide to Your Topic",
                "Complete Overview of Your Subject"
            ]
    
    def generate_meta_description(self, content: str, title: str) -> str:
        """Generate SEO meta description."""
        prompt = f"""Create a compelling SEO meta description (around 155 characters) for this blog post:

Title: {title}
Content: {content[:500]}...

The description should:
- Be around 155 characters
- Include relevant keywords
- Be compelling and informative
- Encourage clicks

Meta description:"""

        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=50,
                temperature=0.5
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Meta description generation failed: {e}")
            return f"Discover key insights about {title[:50]}... Learn more in this comprehensive guide."
    
    def generate_slug(self, title: str) -> str:
        """Generate SEO-friendly slug from title."""
        # Convert to lowercase and replace spaces with hyphens
        slug = re.sub(r'[^\w\s-]', '', title.lower())
        slug = re.sub(r'[-\s]+', '-', slug)
        
        # Limit to 8 tokens
        tokens = slug.split('-')[:8]
        return '-'.join(tokens)
    
    def calculate_serp_score(self, title: str, meta_description: str, keywords: List[str]) -> float:
        """Calculate SERP performance prediction score (mock implementation)."""
        # This is a simplified scoring system
        # In production, you'd use an actual XGBoost model
        
        score = 0.5  # Base score
        
        # Title length score
        if 30 <= len(title) <= 60:
            score += 0.2
        
        # Meta description length score  
        if 140 <= len(meta_description) <= 160:
            score += 0.1
        
        # Keyword presence score
        title_lower = title.lower()
        keyword_matches = sum(1 for kw in keywords if kw.lower() in title_lower)
        score += min(keyword_matches * 0.1, 0.2)
        
        return min(score, 1.0)
    
    def process_blog_content(self, body_markdown: str, tone: str = 'formal') -> Dict:
        """Main processing pipeline for blog suggestions."""
        try:
            # Find similar titles from corpus
            similar_titles = self.find_similar_titles(body_markdown, top_k=5)
            similar_title_texts = [title for title, score in similar_titles]
            
            # Generate title suggestions
            suggested_titles = self.generate_title_suggestions(
                body_markdown, tone, similar_title_texts
            )
            
            # Use best title for other generations
            best_title = suggested_titles[0] if suggested_titles else "Blog Post Title"
            
            # Generate meta description
            meta_description = self.generate_meta_description(body_markdown, best_title)
            
            # Generate slug
            slug = self.generate_slug(best_title)
            
            # Extract keywords
            keywords = self.extract_keywords(body_markdown)
            
            # Calculate SERP score
            serp_score = self.calculate_serp_score(best_title, meta_description, keywords)
            
            return {
                'titles': suggested_titles,
                'meta_description': meta_description,
                'slug': slug,
                'keywords': keywords,
                'serp_score': serp_score
            }
            
        except Exception as e:
            logger.error(f"Blog content processing failed: {e}")
            raise
