from datetime import datetime
from src.models.user import db

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    message_id = db.Column(db.String(100), unique=True, nullable=False)  # Flock message ID
    from_user = db.Column(db.String(100), nullable=False)  # Sender user ID
    to_chat = db.Column(db.String(100), nullable=False)  # Recipient chat/group ID
    text = db.Column(db.Text, nullable=False)  # Message content
    message_type = db.Column(db.String(50), default='message')  # Message type
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)  # When message was received
    processed = db.Column(db.Boolean, default=False)  # Whether message has been analyzed
    
    def __repr__(self):
        return f'<Message {self.message_id}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'message_id': self.message_id,
            'from_user': self.from_user,
            'to_chat': self.to_chat,
            'text': self.text,
            'message_type': self.message_type,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'processed': self.processed
        }
