from flask import Blueprint, request, jsonify
from src.models.message import Message, db
import logging

webhook_bp = Blueprint('webhook', __name__)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@webhook_bp.route('/flock-webhook', methods=['POST'])
def receive_flock_message():
    """
    Endpoint to receive messages from Flock outgoing webhook
    Expected JSON payload:
    {
        "id": "message-id",
        "from": "user-id", 
        "to": "chat-id",
        "type": "message",
        "text": "message content"
    }
    """
    try:
        # Verify webhook token (optional security measure)
        webhook_token = request.args.get('token')
        if webhook_token:
            # In production, verify this token matches your webhook configuration
            logger.info(f"Received webhook with token: {webhook_token}")
        
        # Get JSON payload
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No JSON data provided'}), 400
        
        # Extract message data
        message_id = data.get('id')
        from_user = data.get('from')
        to_chat = data.get('to')
        message_type = data.get('type', 'message')
        text = data.get('text', '')
        
        # Validate required fields
        if not all([message_id, from_user, to_chat]):
            return jsonify({'error': 'Missing required fields'}), 400
        
        # Check if message already exists
        existing_message = Message.query.filter_by(message_id=message_id).first()
        if existing_message:
            logger.info(f"Message {message_id} already exists, skipping")
            return jsonify({'status': 'duplicate', 'message': 'Message already processed'}), 200
        
        # Create new message record
        new_message = Message(
            message_id=message_id,
            from_user=from_user,
            to_chat=to_chat,
            text=text,
            message_type=message_type
        )
        
        # Save to database
        db.session.add(new_message)
        db.session.commit()
        
        logger.info(f"Stored message {message_id} from {from_user}")
        
        return jsonify({
            'status': 'success',
            'message': 'Message stored successfully',
            'id': new_message.id
        }), 200
        
    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}")
        db.session.rollback()
        return jsonify({'error': 'Internal server error'}), 500

@webhook_bp.route('/messages', methods=['GET'])
def get_messages():
    """
    API endpoint to retrieve stored messages
    Query parameters:
    - limit: number of messages to return (default: 50)
    - processed: filter by processed status (true/false)
    """
    try:
        limit = request.args.get('limit', 50, type=int)
        processed = request.args.get('processed')
        
        query = Message.query
        
        if processed is not None:
            processed_bool = processed.lower() == 'true'
            query = query.filter_by(processed=processed_bool)
        
        messages = query.order_by(Message.timestamp.desc()).limit(limit).all()
        
        return jsonify({
            'messages': [msg.to_dict() for msg in messages],
            'count': len(messages)
        }), 200
        
    except Exception as e:
        logger.error(f"Error retrieving messages: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@webhook_bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'service': 'flock-message-analyzer'}), 200
