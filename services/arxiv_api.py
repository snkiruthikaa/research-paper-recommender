import arxiv
import feedparser
import requests

def fetch_arxiv_papers(query, max_results=30):
    try:
        client = arxiv.Client()
        search = arxiv.Search(
            query=query,
            max_results=max_results,
            sort_by=arxiv.SortCriterion.Relevance
        )
        
        papers = []
        for result in client.results(search):
            abstract = result.summary
            if len(abstract) > 500:
                abstract = abstract[:500] + "..."
            
            papers.append({
                'title': result.title,
                'abstract': abstract,
                'authors': [author.name for author in result.authors][:5],
                'url': result.entry_id,
                'source': 'arXiv',
                'published': result.published.strftime("%Y-%m-%d") if result.published else "Unknown",
                'doi': result.doi if result.doi else ""
            })
        
        return papers
    
    except Exception as e:
        print(f"Error fetching from arXiv: {e}")
        return []