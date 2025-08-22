from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
import json
import os

assistant_bp = Blueprint('assistant', __name__, url_prefix='/assistant')

def load_knowledge_base():
    """Load the AI assistant knowledge base"""
    try:
        with open('knowledge_base.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return {"responses": []}

def find_best_response(query, knowledge_base):
    """Find the best response based on keyword matching"""
    query_lower = query.lower()
    best_match = None
    max_matches = 0
    
    for response in knowledge_base.get('responses', []):
        matches = 0
        for keyword in response.get('keywords', []):
            if keyword.lower() in query_lower:
                matches += 1
        
        if matches > max_matches:
            max_matches = matches
            best_match = response
    
    if best_match:
        return best_match['response']
    else:
        return "I'm sorry, I don't have information about that. Could you try asking about crops, farming techniques, pest control, or equipment?"

@assistant_bp.route('/chat')
@login_required
def chat():
    return render_template('assistant/chat.html')

@assistant_bp.route('/ask', methods=['POST'])
@login_required
def ask():
    query = request.form.get('query', '').strip()
    
    if not query:
        return jsonify({'error': 'Please enter a question'})
    
    knowledge_base = load_knowledge_base()
    response = find_best_response(query, knowledge_base)
    
    return jsonify({
        'query': query,
        'response': response
    })

@assistant_bp.route('/api/ask', methods=['POST'])
@login_required
def api_ask():
    """API endpoint for AJAX requests"""
    data = request.get_json()
    query = data.get('query', '').strip()
    
    if not query:
        return jsonify({'error': 'Please enter a question'})
    
    knowledge_base = load_knowledge_base()
    response = find_best_response(query, knowledge_base)
    
    return jsonify({
        'query': query,
        'response': response
    })
