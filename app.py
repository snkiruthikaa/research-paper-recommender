from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_login import LoginManager, UserMixin, login_user, logout_user, current_user, login_required
from services.arxiv_api import fetch_arxiv_papers
from services.pubmed_api import fetch_pubmed_papers
from services.recommender import rank_papers
import json
import os
from datetime import datetime

app = Flask(__name__)

# Configuration
app.config['SECRET_KEY'] = 'your-secret-key-change-this-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize extensions
db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please log in to access this page.'

# ============ DATABASE MODELS ============

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    theme_preference = db.Column(db.String(10), default='light')
    
    saved_papers = db.relationship('SavedPaper', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')
    
    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)

class SavedPaper(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    title = db.Column(db.String(500), nullable=False)
    url = db.Column(db.String(500), nullable=False)
    authors = db.Column(db.Text, nullable=True)
    source = db.Column(db.String(50), nullable=True)
    relevance_score = db.Column(db.Float, nullable=True)
    published = db.Column(db.String(50), nullable=True)
    abstract = db.Column(db.Text, nullable=True)
    notes = db.Column(db.Text, nullable=True)
    saved_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'url': self.url,
            'authors': self.authors,
            'source': self.source,
            'relevance_score': self.relevance_score,
            'published': self.published,
            'abstract': self.abstract,
            'notes': self.notes,
            'saved_at': self.saved_at.strftime("%Y-%m-%d") if self.saved_at else None
        }

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Make theme available to all templates
@app.context_processor
def inject_theme():
    theme = session.get('theme', 'light')
    return {'theme': theme}

# ============ PAGE ROUTES ============

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/search')
def search_page():
    return render_template('search.html')

@app.route('/results')
def results_page():
    topic = request.args.get('topic', '')
    
    if not topic:
        return render_template('results.html', topic="", papers=[])
    
    arxiv_papers = fetch_arxiv_papers(topic, max_results=30)
    pubmed_papers = fetch_pubmed_papers(topic, max_results=30)
    all_papers = arxiv_papers + pubmed_papers
    ranked_papers = rank_papers(topic, all_papers)
    
    return render_template('results.html', topic=topic, papers=ranked_papers)

@app.route('/saved')
@login_required
def saved_page():
    return render_template('saved.html')

@app.route('/profile')
@login_required
def profile():
    return render_template('profile.html', user=current_user)

# ============ AUTHENTICATION ROUTES ============

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        
        existing_user = User.query.filter((User.username == username) | (User.email == email)).first()
        if existing_user:
            flash('Username or email already exists!', 'danger')
            return redirect(url_for('signup'))
        
        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        flash('Account created successfully! Please log in.', 'success')
        return redirect(url_for('login'))
    
    theme = session.get('theme', 'light')
    return render_template('signup.html', theme=theme)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            session['theme'] = user.theme_preference
            flash(f'Welcome back, {user.username}!', 'success')
            return redirect(url_for('home'))
        else:
            flash('Invalid email or password!', 'danger')
    
    theme = session.get('theme', 'light')
    return render_template('login.html', theme=theme)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('home'))

# ============ THEME ROUTE ============

@app.route('/toggle_theme', methods=['POST'])
@login_required
def toggle_theme():
    data = request.get_json()
    theme = data.get('theme', 'light')
    current_user.theme_preference = theme
    db.session.commit()
    session['theme'] = theme
    return jsonify({"success": True})

# ============ API ROUTES ============

@app.route('/api/save', methods=['POST'])
@login_required
def save_paper():
    try:
        data = request.get_json()
        
        existing = SavedPaper.query.filter_by(
            user_id=current_user.id,
            url=data.get('url')
        ).first()
        
        if existing:
            return jsonify({"success": False, "message": "Paper already saved!"})
        
        paper = SavedPaper(
            user_id=current_user.id,
            title=data.get('title'),
            url=data.get('url'),
            authors=data.get('authors'),
            source=data.get('source'),
            relevance_score=data.get('relevance_score'),
            published=data.get('published'),
            abstract=data.get('abstract')
        )
        db.session.add(paper)
        db.session.commit()
        
        return jsonify({"success": True, "message": "Paper saved successfully!"})
    
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route('/api/get_saved', methods=['GET'])
@login_required
def get_saved_papers():
    saved_papers = SavedPaper.query.filter_by(user_id=current_user.id).order_by(SavedPaper.saved_at.desc()).all()
    return jsonify({"success": True, "papers": [p.to_dict() for p in saved_papers]})

@app.route('/api/remove_saved', methods=['POST'])
@login_required
def remove_saved_paper():
    try:
        data = request.get_json()
        paper_id = data.get('paper_id')
        
        paper = SavedPaper.query.filter_by(id=paper_id, user_id=current_user.id).first()
        if paper:
            db.session.delete(paper)
            db.session.commit()
            return jsonify({"success": True, "message": "Paper removed!"})
        
        return jsonify({"success": False, "message": "Paper not found"})
    
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route('/api/update_notes', methods=['POST'])
@login_required
def update_notes():
    try:
        data = request.get_json()
        paper_id = data.get('paper_id')
        notes = data.get('notes')
        
        paper = SavedPaper.query.filter_by(id=paper_id, user_id=current_user.id).first()
        if paper:
            paper.notes = notes
            db.session.commit()
            return jsonify({"success": True, "message": "Note saved!"})
        
        return jsonify({"success": False, "message": "Paper not found"})
    
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route('/api/stats', methods=['GET'])
@login_required
def get_stats():
    saved_papers = SavedPaper.query.filter_by(user_id=current_user.id).all()
    
    arxiv_count = sum(1 for p in saved_papers if p.source == 'arXiv')
    pubmed_count = sum(1 for p in saved_papers if p.source == 'PubMed')
    avg_relevance = 0
    if saved_papers:
        scores = [p.relevance_score for p in saved_papers if p.relevance_score]
        if scores:
            avg_relevance = sum(scores) / len(scores)
    
    return jsonify({
        "success": True,
        "stats": {
            "total_saved": len(saved_papers),
            "arxiv_count": arxiv_count,
            "pubmed_count": pubmed_count,
            "avg_relevance": round(avg_relevance, 2)
        }
    })

@app.route('/api/similar', methods=['POST'])
def similar_papers():
    try:
        data = request.get_json()
        title = data.get('title', '')
        
        if not title:
            return jsonify({"success": False, "message": "No title provided"})
        
        arxiv_papers = fetch_arxiv_papers(title, max_results=5)
        pubmed_papers = fetch_pubmed_papers(title, max_results=5)
        all_papers = arxiv_papers + pubmed_papers
        ranked_papers = rank_papers(title, all_papers)
        
        similar = []
        for paper in ranked_papers[:5]:
            similar.append({
                'title': paper.get('title', ''),
                'url': paper.get('url', ''),
                'authors': paper.get('authors', []),
                'source': paper.get('source', ''),
                'relevance_score': paper.get('relevance_score', 0),
                'published': paper.get('published', 'Unknown'),
                'abstract': paper.get('abstract', '')
            })
        
        return jsonify({"success": True, "papers": similar})
    
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

if __name__ == '__main__':
    app.run(debug=True)