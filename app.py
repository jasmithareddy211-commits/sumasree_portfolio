# app.py
from flask import Flask, render_template, request, jsonify, session
from pymongo import MongoClient
from bson.objectid import ObjectId
from datetime import datetime
import os
from dotenv import load_dotenv
import bcrypt

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'your-secret-key-here')

# MongoDB Connection
MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
client = MongoClient(MONGO_URI)
db = client['portfolio_db']

# Collections
profiles_collection = db['profiles']
messages_collection = db['messages']
visitors_collection = db['visitors']
projects_collection = db['projects']

# Default Profile Data (from your resume)
default_profile = {
    'name': 'Jupuru Suma Sree',
    'email': 'jupurusumree@gmail.com',
    'phone': '+91 9912869006',
    'github': 'https://github.com/sumasree',
    'linkedin': 'https://linkedin.com/in/jupuru-suma-sree',
    'summary': 'Motivated and enthusiastic engineering student with strong problem-solving and coding skills. Passionate about learning new technologies and building practical projects. Possesses good leadership and communication abilities.',
    'education': [
        {'degree': 'B.Tech (Pursuing)', 'institution': 'Gouthami Institute of Technology and Management for Women', 'year': '2025-2029', 'score': 'CGPA: 7.1'},
        {'degree': 'Intermediate', 'institution': 'Sri Shirdi Sai Junior College', 'year': '2023-2025', 'score': 'Percentage: 81%'},
        {'degree': '10th Standard', 'institution': 'Municipal High School Second Model', 'year': '2022-2023', 'score': 'Grade: 72%'}
    ],
    'skills': ['Python', 'C Programming', 'Problem Solving', 'JavaScript', 'HTML/CSS', 'Flask', 'MongoDB'],
    'certifications': [
        {'name': 'C Programming Certificate', 'issuer': 'Recognized Institution'},
        {'name': 'Python Basics', 'issuer': 'Self-paced Learning'}
    ],
    'soft_skills': ['Leadership Qualities', 'Communication Skills', 'Team Collaboration', 'Time Management', 'Adaptability'],
    'hobbies': ['Travelling', 'Reading Books', 'Coding Challenges', 'Learning New Technologies']
}

# Initialize database with default profile if empty
def init_db():
    if profiles_collection.count_documents({}) == 0:
        profiles_collection.insert_one(default_profile)
    if projects_collection.count_documents({}) == 0:
        default_projects = [
            {'name': 'Modern Portfolio Website', 'description': 'A fully responsive personal portfolio website built with Flask, MongoDB, HTML5, CSS3, and JavaScript.', 'technologies': ['Flask', 'MongoDB', 'HTML/CSS', 'JavaScript'], 'date_created': datetime.now()},
            {'name': 'Problem Solving Repository', 'description': 'Collection of algorithmic solutions and coding challenges solved in Python and C.', 'technologies': ['Python', 'C', 'Algorithms'], 'date_created': datetime.now()}
        ]
        projects_collection.insert_many(default_projects)

# Routes
@app.route('/')
def home():
    # Track visitor
    visitor_ip = request.remote_addr
    visitor_data = {
        'ip': visitor_ip,
        'timestamp': datetime.now(),
        'user_agent': request.headers.get('User-Agent')
    }
    visitors_collection.insert_one(visitor_data)
    
    # Get profile data from MongoDB
    profile = profiles_collection.find_one({})
    if profile:
        profile['_id'] = str(profile['_id'])
    
    # Get projects
    projects = list(projects_collection.find({}).sort('date_created', -1))
    for project in projects:
        project['_id'] = str(project['_id'])
    
    # Visitor count
    visitor_count = visitors_collection.count_documents({})
    
    return render_template('index.html', profile=profile, projects=projects, visitor_count=visitor_count)

@app.route('/api/contact', methods=['POST'])
def contact():
    """Handle contact form submissions"""
    try:
        data = request.json
        message = {
            'name': data.get('name'),
            'email': data.get('email'),
            'subject': data.get('subject'),
            'message': data.get('message'),
            'timestamp': datetime.now(),
            'status': 'unread'
        }
        result = messages_collection.insert_one(message)
        return jsonify({'success': True, 'message_id': str(result.inserted_id)}), 200
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/messages', methods=['GET'])
def get_messages():
    """Get all messages (admin only - you can add authentication later)"""
    messages = list(messages_collection.find({}).sort('timestamp', -1))
    for msg in messages:
        msg['_id'] = str(msg['_id'])
        msg['timestamp'] = msg['timestamp'].isoformat()
    return jsonify(messages)

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get website statistics"""
    stats = {
        'total_visitors': visitors_collection.count_documents({}),
        'today_visitors': visitors_collection.count_documents({
            'timestamp': {'$gte': datetime.now().replace(hour=0, minute=0, second=0)}
        }),
        'total_messages': messages_collection.count_documents({}),
        'unread_messages': messages_collection.count_documents({'status': 'unread'})
    }
    return jsonify(stats)

@app.route('/admin')
def admin_panel():
    """Simple admin panel to view messages"""
    # In production, add authentication here
    messages = list(messages_collection.find({}).sort('timestamp', -1).limit(50))
    for msg in messages:
        msg['_id'] = str(msg['_id'])
    stats = {
        'total_visitors': visitors_collection.count_documents({}),
        'total_messages': messages_collection.count_documents({})
    }
    return render_template('admin.html', messages=messages, stats=stats)

# Initialize database
init_db()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=False, host='0.0.0.0', port=port)