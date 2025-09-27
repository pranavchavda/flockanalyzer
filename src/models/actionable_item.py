from datetime import datetime
from src.models.user import db

class ActionableItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    message_id = db.Column(db.Integer, db.ForeignKey('message.id'), nullable=False)
    item_type = db.Column(db.String(50), nullable=False)  # 'task', 'deadline', 'question', 'decision'
    content = db.Column(db.Text, nullable=False)  # The actionable item text
    priority = db.Column(db.String(20), default='medium')  # 'low', 'medium', 'high'
    due_date = db.Column(db.DateTime, nullable=True)  # Extracted due date if any
    assigned_to = db.Column(db.String(100), nullable=True)  # User ID if assigned
    status = db.Column(db.String(20), default='open')  # 'open', 'in_progress', 'completed'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationship to Message
    message = db.relationship('Message', backref=db.backref('actionable_items', lazy=True))
    
    def __repr__(self):
        return f'<ActionableItem {self.item_type}: {self.content[:50]}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'message_id': self.message_id,
            'item_type': self.item_type,
            'content': self.content,
            'priority': self.priority,
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'assigned_to': self.assigned_to,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
