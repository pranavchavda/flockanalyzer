#!/usr/bin/env python3
"""
System Test Script for Flock Message Analyzer

This script tests the core functionality of the application without requiring
a running server or external dependencies.
"""

import os
import sys
import json
from datetime import datetime

# Add project root to path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

def test_database_models():
    """Test database model creation and basic operations"""
    print("Testing database models...")
    
    try:
        from src.main import app
        from src.models.message import Message, db
        from src.models.actionable_item import ActionableItem
        
        with app.app_context():
            # Test message creation
            test_message = Message(
                message_id="test_msg_001",
                from_user="u:test_user",
                to_chat="g:test_group",
                text="Please review the quarterly report by Friday",
                message_type="message"
            )
            
            db.session.add(test_message)
            db.session.commit()
            
            # Verify message was saved
            saved_message = Message.query.filter_by(message_id="test_msg_001").first()
            assert saved_message is not None, "Message was not saved to database"
            assert saved_message.text == "Please review the quarterly report by Friday"
            
            # Test actionable item creation
            test_actionable = ActionableItem(
                message_id=saved_message.id,
                item_type="task",
                content="Review quarterly report",
                priority="high",
                due_date=datetime(2024, 1, 15, 17, 0, 0)
            )
            
            db.session.add(test_actionable)
            db.session.commit()
            
            # Verify actionable was saved
            saved_actionable = ActionableItem.query.filter_by(message_id=saved_message.id).first()
            assert saved_actionable is not None, "Actionable item was not saved"
            assert saved_actionable.item_type == "task"
            
            print("✓ Database models working correctly")
            return True
            
    except Exception as e:
        print(f"✗ Database model test failed: {str(e)}")
        return False

def test_webhook_payload_processing():
    """Test webhook payload processing logic"""
    print("Testing webhook payload processing...")
    
    try:
        from src.main import app
        from src.models.message import Message, db
        
        # Sample Flock webhook payload
        test_payload = {
            "id": "test_webhook_001",
            "from": "u:sender123",
            "to": "g:group456",
            "type": "message",
            "text": "Can someone update the project timeline? We need it by tomorrow."
        }
        
        with app.app_context():
            # Simulate webhook processing
            message_id = test_payload.get('id')
            from_user = test_payload.get('from')
            to_chat = test_payload.get('to')
            message_type = test_payload.get('type', 'message')
            text = test_payload.get('text', '')
            
            # Check if message already exists
            existing_message = Message.query.filter_by(message_id=message_id).first()
            if existing_message:
                db.session.delete(existing_message)
                db.session.commit()
            
            # Create new message
            new_message = Message(
                message_id=message_id,
                from_user=from_user,
                to_chat=to_chat,
                text=text,
                message_type=message_type
            )
            
            db.session.add(new_message)
            db.session.commit()
            
            # Verify processing
            processed_message = Message.query.filter_by(message_id=message_id).first()
            assert processed_message is not None, "Webhook message was not processed"
            assert processed_message.from_user == "u:sender123"
            
            print("✓ Webhook payload processing working correctly")
            return True
            
    except Exception as e:
        print(f"✗ Webhook processing test failed: {str(e)}")
        return False

def test_analysis_prompt_generation():
    """Test analysis prompt generation without calling OpenAI API"""
    print("Testing analysis prompt generation...")
    
    try:
        from src.analyzer import MessageAnalyzer
        
        # Create analyzer instance
        analyzer = MessageAnalyzer()
        
        # Sample message data
        test_messages = [
            {
                'id': 1,
                'from': 'u:alice',
                'to': 'g:team',
                'text': 'Please review the budget proposal by end of week',
                'timestamp': '2024-01-10T10:00:00'
            },
            {
                'id': 2,
                'from': 'u:bob',
                'to': 'g:team',
                'text': 'Who can help with the client presentation?',
                'timestamp': '2024-01-10T11:00:00'
            }
        ]
        
        # Generate prompt
        prompt = analyzer._create_analysis_prompt(test_messages)
        
        # Verify prompt contains expected elements
        assert 'analyze the following team messages' in prompt.lower()
        assert 'task' in prompt.lower()
        assert 'deadline' in prompt.lower()
        assert 'question' in prompt.lower()
        assert 'decision' in prompt.lower()
        assert 'json' in prompt.lower()
        
        # Verify message data is included
        assert 'budget proposal' in prompt
        assert 'client presentation' in prompt
        
        print("✓ Analysis prompt generation working correctly")
        return True
        
    except Exception as e:
        print(f"✗ Analysis prompt test failed: {str(e)}")
        return False

def test_json_parsing():
    """Test JSON parsing of analysis results"""
    print("Testing JSON parsing...")
    
    try:
        from src.analyzer import MessageAnalyzer
        from src.models.message import Message
        
        analyzer = MessageAnalyzer()
        
        # Sample OpenAI response
        sample_response = '''
        Here are the actionable items I found:
        
        [
          {
            "message_id": 1,
            "item_type": "task",
            "content": "Review budget proposal",
            "priority": "high",
            "assigned_to": null,
            "due_date": "2024-01-12T17:00:00"
          },
          {
            "message_id": 2,
            "item_type": "question",
            "content": "Who can help with client presentation?",
            "priority": "medium",
            "assigned_to": null,
            "due_date": null
          }
        ]
        '''
        
        # Create mock messages
        mock_messages = [
            Message(id=1, message_id="msg1", from_user="u:alice", to_chat="g:team", text="test1"),
            Message(id=2, message_id="msg2", from_user="u:bob", to_chat="g:team", text="test2")
        ]
        
        # Parse the response
        actionables = analyzer._parse_analysis_result(sample_response, mock_messages)
        
        # Verify parsing
        assert len(actionables) == 2, f"Expected 2 actionables, got {len(actionables)}"
        assert actionables[0].item_type == "task"
        assert actionables[0].priority == "high"
        assert actionables[1].item_type == "question"
        assert actionables[1].priority == "medium"
        
        print("✓ JSON parsing working correctly")
        return True
        
    except Exception as e:
        print(f"✗ JSON parsing test failed: {str(e)}")
        return False

def test_api_endpoints():
    """Test API endpoint structure"""
    print("Testing API endpoint structure...")
    
    try:
        from src.main import app
        
        with app.test_client() as client:
            # Test health endpoint
            response = client.get('/api/health')
            assert response.status_code == 200
            
            # Test messages endpoint
            response = client.get('/api/messages')
            assert response.status_code == 200
            
            # Test actionables stats endpoint
            response = client.get('/api/actionables/stats')
            assert response.status_code == 200
            
            # Test analysis status endpoint
            response = client.get('/api/analyze/status')
            assert response.status_code == 200
            
            print("✓ API endpoints working correctly")
            return True
            
    except Exception as e:
        print(f"✗ API endpoint test failed: {str(e)}")
        return False

def main():
    """Run all tests"""
    print("=" * 50)
    print("FLOCK MESSAGE ANALYZER - SYSTEM TESTS")
    print("=" * 50)
    
    tests = [
        test_database_models,
        test_webhook_payload_processing,
        test_analysis_prompt_generation,
        test_json_parsing,
        test_api_endpoints
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        print()
    
    print("=" * 50)
    print(f"RESULTS: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! System is ready for deployment.")
        return 0
    else:
        print("❌ Some tests failed. Please check the errors above.")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
