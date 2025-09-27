from flask import Blueprint, request, jsonify
from src.models.actionable_item import ActionableItem, db
from src.models.message import Message
import logging

actionables_bp = Blueprint('actionables', __name__)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@actionables_bp.route('/actionables', methods=['GET'])
def get_actionables():
    """
    Get actionable items with optional filtering
    Query parameters:
    - status: filter by status (open, in_progress, completed)
    - item_type: filter by type (task, deadline, question, decision)
    - priority: filter by priority (low, medium, high)
    - limit: number of items to return (default: 50)
    """
    try:
        status = request.args.get('status')
        item_type = request.args.get('item_type')
        priority = request.args.get('priority')
        limit = request.args.get('limit', 50, type=int)
        
        query = ActionableItem.query
        
        if status:
            query = query.filter_by(status=status)
        if item_type:
            query = query.filter_by(item_type=item_type)
        if priority:
            query = query.filter_by(priority=priority)
        
        actionables = query.order_by(ActionableItem.created_at.desc()).limit(limit).all()
        
        return jsonify({
            'actionables': [item.to_dict() for item in actionables],
            'count': len(actionables)
        }), 200
        
    except Exception as e:
        logger.error(f"Error retrieving actionables: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500

@actionables_bp.route('/actionables/<int:item_id>', methods=['PUT'])
def update_actionable(item_id):
    """
    Update an actionable item
    """
    try:
        item = ActionableItem.query.get_or_404(item_id)
        data = request.get_json()
        
        # Update allowed fields
        if 'status' in data:
            item.status = data['status']
        if 'priority' in data:
            item.priority = data['priority']
        if 'assigned_to' in data:
            item.assigned_to = data['assigned_to']
        
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': 'Actionable item updated',
            'item': item.to_dict()
        }), 200
        
    except Exception as e:
        logger.error(f"Error updating actionable: {str(e)}")
        db.session.rollback()
        return jsonify({'error': 'Internal server error'}), 500

@actionables_bp.route('/actionables/stats', methods=['GET'])
def get_actionables_stats():
    """
    Get statistics about actionable items
    """
    try:
        total = ActionableItem.query.count()
        open_items = ActionableItem.query.filter_by(status='open').count()
        in_progress = ActionableItem.query.filter_by(status='in_progress').count()
        completed = ActionableItem.query.filter_by(status='completed').count()
        
        # Count by type
        tasks = ActionableItem.query.filter_by(item_type='task').count()
        deadlines = ActionableItem.query.filter_by(item_type='deadline').count()
        questions = ActionableItem.query.filter_by(item_type='question').count()
        decisions = ActionableItem.query.filter_by(item_type='decision').count()
        
        # Count by priority
        high_priority = ActionableItem.query.filter_by(priority='high').count()
        medium_priority = ActionableItem.query.filter_by(priority='medium').count()
        low_priority = ActionableItem.query.filter_by(priority='low').count()
        
        return jsonify({
            'total': total,
            'by_status': {
                'open': open_items,
                'in_progress': in_progress,
                'completed': completed
            },
            'by_type': {
                'task': tasks,
                'deadline': deadlines,
                'question': questions,
                'decision': decisions
            },
            'by_priority': {
                'high': high_priority,
                'medium': medium_priority,
                'low': low_priority
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting stats: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500
