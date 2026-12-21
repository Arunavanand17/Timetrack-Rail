from flask import Blueprint, jsonify, request
from timetrack.services.ai_service import answer_assistant_question
from timetrack.services.security import rate_limit

ai_bp = Blueprint('ai', __name__, url_prefix='/api')


@ai_bp.post('/assistant')
@rate_limit('assistant', max_requests=25, window_seconds=60)
def assistant():
    data = request.get_json(silent=True) or {}
    question = str(data.get('message') or data.get('question') or '').strip()
    if not question:
        return jsonify(error='Please enter a question.'), 400
    if len(question) > 1500:
        return jsonify(error='Question is too long (maximum 1500 characters).'), 400
    context = data.get('context') if isinstance(data.get('context'), dict) else None
    reply, mode = answer_assistant_question(question, context)
    return jsonify(mode=mode, reply=reply)
