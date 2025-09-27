from flask import Blueprint, request, jsonify
from src.analyzer import MessageAnalyzer, run_daily_analysis
import logging

analysis_bp = Blueprint('analysis', __name__)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@analysis_bp.route('/analyze', methods=['POST'])
def trigger_analysis():
    """
    Trigger message analysis manually
    Query parameters:
    - days_back: Number of days to analyze (default: 1)
    """
    try:
        days_back = request.args.get('days_back', 1, type=int)
        
        analyzer = MessageAnalyzer()
        result = analyzer.analyze_messages(days_back=days_back)
        
        return jsonify({
            'status': 'success',
            'message': f'Analysis completed for last {days_back} days',
            'result': result
        }), 200
        
    except Exception as e:
        logger.error(f"Manual analysis failed: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Analysis failed: {str(e)}'
        }), 500

@analysis_bp.route('/analyze/daily', methods=['POST'])
def trigger_daily_analysis():
    """
    Trigger the standard daily analysis (last 24 hours)
    """
    try:
        result = run_daily_analysis()
        
        return jsonify({
            'status': 'success',
            'message': 'Daily analysis completed',
            'result': result
        }), 200
        
    except Exception as e:
        logger.error(f"Daily analysis failed: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Daily analysis failed: {str(e)}'
        }), 500

@analysis_bp.route('/analyze/status', methods=['GET'])
def get_analysis_status():
    """
    Get the current analysis status and statistics
    """
    try:
        from src.models.message import Message
        from src.models.actionable_item import ActionableItem
        
        total_messages = Message.query.count()
        processed_messages = Message.query.filter_by(processed=True).count()
        unprocessed_messages = total_messages - processed_messages
        total_actionables = ActionableItem.query.count()
        
        return jsonify({
            'total_messages': total_messages,
            'processed_messages': processed_messages,
            'unprocessed_messages': unprocessed_messages,
            'total_actionables': total_actionables,
            'processing_rate': round((processed_messages / total_messages * 100) if total_messages > 0 else 0, 2)
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting analysis status: {str(e)}")
        return jsonify({'error': 'Internal server error'}), 500
