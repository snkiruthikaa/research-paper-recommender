from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
import re

def preprocess_text(text):
    if not text:
        return ""
    text = text.lower()
    text = re.sub(r'[^a-zA-Z\s]', '', text)
    text = ' '.join(text.split())
    return text

def rank_papers(query, papers):
    if not papers:
        return []
    
    processed_query = preprocess_text(query)
    
    paper_texts = []
    for paper in papers:
        title = preprocess_text(paper.get('title', ''))
        abstract = preprocess_text(paper.get('abstract', ''))
        combined_text = title + " " + abstract
        paper_texts.append(combined_text)
    
    all_texts = [processed_query] + paper_texts
    
    vectorizer = TfidfVectorizer(stop_words='english', max_features=1000)
    
    try:
        tfidf_matrix = vectorizer.fit_transform(all_texts)
        query_vector = tfidf_matrix[0:1]
        paper_vectors = tfidf_matrix[1:]
        similarities = cosine_similarity(query_vector, paper_vectors).flatten()
        
        for i, paper in enumerate(papers):
            score = similarities[i] if i < len(similarities) else 0
            paper['relevance_score'] = round(float(score) * 100, 2)
        
        ranked_papers = sorted(papers, key=lambda x: x.get('relevance_score', 0), reverse=True)
        return ranked_papers
    
    except Exception as e:
        print(f"Error in ranking: {e}")
        for paper in papers:
            paper['relevance_score'] = 0
        return papers