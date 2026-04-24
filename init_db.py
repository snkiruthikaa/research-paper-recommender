from app import app, db

with app.app_context():
    db.create_all()
    print("✅ Database created successfully!")
    print("You can now run: python app.py")