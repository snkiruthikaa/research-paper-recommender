import requests
import xml.etree.ElementTree as ET
import re

def fetch_pubmed_papers(query, max_results=30):
    """
    Fetch papers from PubMed with better abstract extraction
    """
    try:
        base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
        
        # First, search for paper IDs
        search_url = f"{base_url}esearch.fcgi"
        search_params = {
            'db': 'pubmed',
            'term': query,
            'retmax': max_results,
            'retmode': 'json',
            'sort': 'relevance'
        }
        
        search_response = requests.get(search_url, params=search_params, timeout=15)
        search_data = search_response.json()
        
        paper_ids = search_data.get('esearchresult', {}).get('idlist', [])
        
        if not paper_ids:
            return []
        
        # Fetch detailed summaries (includes abstracts)
        summary_url = f"{base_url}esummary.fcgi"
        summary_params = {
            'db': 'pubmed',
            'id': ','.join(paper_ids),
            'retmode': 'json'
        }
        
        summary_response = requests.get(summary_url, params=summary_params, timeout=15)
        summary_data = summary_response.json()
        
        # Also fetch full records for abstracts using efetch
        fetch_url = f"{base_url}efetch.fcgi"
        fetch_params = {
            'db': 'pubmed',
            'id': ','.join(paper_ids[:10]),  # Limit to 10 for speed
            'retmode': 'xml',
            'rettype': 'abstract'
        }
        
        fetch_response = requests.get(fetch_url, params=fetch_params, timeout=15)
        
        # Parse XML to extract abstracts
        abstracts_dict = {}
        if fetch_response.status_code == 200:
            root = ET.fromstring(fetch_response.content)
            for article in root.findall('.//PubmedArticle'):
                pmid = article.find('.//PMID')
                if pmid is not None:
                    pmid_text = pmid.text
                    abstract_text = ""
                    abstract_elem = article.find('.//Abstract')
                    if abstract_elem is not None:
                        abstract_parts = abstract_elem.findall('.//AbstractText')
                        abstract_text = ' '.join([part.text for part in abstract_parts if part.text])
                    abstracts_dict[pmid_text] = abstract_text if abstract_text else ""
        
        papers = []
        result_map = summary_data.get('result', {})
        
        for paper_id in paper_ids:
            paper_info = result_map.get(paper_id, {})
            
            # Extract authors
            authors = paper_info.get('authors', [])
            author_names = [author.get('name', '') for author in authors if author.get('name')][:5]
            
            # Get abstract from efetch first, then fallback to summary
            abstract = abstracts_dict.get(paper_id, '')
            if not abstract:
                abstract = paper_info.get('abstract', '')
            if not abstract:
                abstract = paper_info.get('title', 'No abstract available for this paper.')
            
            # Format abstract nicely
            abstract = clean_abstract(abstract)
            
            # Get publication date
            pubdate = paper_info.get('pubdate', '')
            if not pubdate:
                epubdate = paper_info.get('epubdate', '')
                pubdate = epubdate if epubdate else 'Unknown'
            
            # Get DOI
            doi = ''
            if 'elocationid' in paper_info:
                doi = paper_info.get('elocationid', '').replace('doi: ', '')
            
            papers.append({
                'title': paper_info.get('title', 'Untitled'),
                'abstract': abstract[:600] + "..." if len(abstract) > 600 else abstract,
                'authors': author_names if author_names else ["Unknown"],
                'url': f"https://pubmed.ncbi.nlm.nih.gov/{paper_id}/",
                'source': 'PubMed',
                'published': pubdate[:10] if pubdate else 'Unknown',
                'doi': doi
            })
        
        return papers
    
    except Exception as e:
        print(f"Error fetching from PubMed: {e}")
        return []


def clean_abstract(abstract):
    """
    Clean and format abstract text
    """
    if not abstract:
        return "No abstract available for this paper."
    
    # Remove special characters and extra spaces
    abstract = re.sub(r'\s+', ' ', abstract)
    abstract = abstract.strip()
    
    # Add period at end if missing
    if abstract and abstract[-1] not in ['.', '!', '?']:
        abstract += '.'
    
    return abstract


def fetch_pubmed_papers_enhanced(query, max_results=30):
    """
    Enhanced PubMed fetcher with better error handling
    """
    try:
        base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
        
        search_params = {
            'db': 'pubmed',
            'term': query,
            'retmax': max_results,
            'retmode': 'xml',
            'sort': 'relevance'
        }
        
        response = requests.get(base_url, params=search_params, timeout=15)
        root = ET.fromstring(response.content)
        
        id_list = root.findall('.//Id')
        if not id_list:
            return []
        
        paper_ids = [id_elem.text for id_elem in id_list]
        
        # Fetch full records
        fetch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
        fetch_params = {
            'db': 'pubmed',
            'id': ','.join(paper_ids),
            'retmode': 'xml',
            'rettype': 'abstract'
        }
        
        fetch_response = requests.get(fetch_url, params=fetch_params, timeout=15)
        
        papers = []
        if fetch_response.status_code == 200:
            root = ET.fromstring(fetch_response.content)
            
            for article in root.findall('.//PubmedArticle'):
                # Get PMID
                pmid_elem = article.find('.//PMID')
                pmid = pmid_elem.text if pmid_elem is not None else ""
                
                # Get Title
                title_elem = article.find('.//ArticleTitle')
                title = title_elem.text if title_elem is not None else "Untitled"
                
                # Get Abstract (improved extraction)
                abstract_text = "No abstract available for this paper."
                abstract_elem = article.find('.//Abstract')
                if abstract_elem is not None:
                    abstract_parts = abstract_elem.findall('.//AbstractText')
                    if abstract_parts:
                        abstract_text = ' '.join([part.text for part in abstract_parts if part.text])
                        abstract_text = clean_abstract(abstract_text)
                
                # Get Authors
                authors = []
                author_list = article.findall('.//Author')
                for author in author_list[:5]:
                    lastname = author.find('LastName')
                    forename = author.find('ForeName')
                    if lastname is not None:
                        author_name = lastname.text
                        if forename is not None:
                            author_name = f"{forename.text} {lastname.text}"
                        authors.append(author_name)
                
                # Get Publication Date
                pubdate_elem = article.find('.//PubDate')
                pubdate = "Unknown"
                if pubdate_elem is not None:
                    year_elem = pubdate_elem.find('Year')
                    if year_elem is not None:
                        pubdate = year_elem.text
                
                # Get DOI
                doi = ""
                doi_elem = article.find(".//ArticleId[@IdType='doi']")
                if doi_elem is not None:
                    doi = doi_elem.text
                
                papers.append({
                    'title': title,
                    'abstract': abstract_text[:600] + "..." if len(abstract_text) > 600 else abstract_text,
                    'authors': authors if authors else ["Unknown"],
                    'url': f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                    'source': 'PubMed',
                    'published': pubdate,
                    'doi': doi
                })
        
        return papers
    
    except Exception as e:
        print(f"Error in enhanced PubMed fetch: {e}")
        return []