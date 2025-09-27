import os
import json
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any
import openai
from src.models.message import Message, db
from src.models.actionable_item import ActionableItem

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MessageAnalyzer:
    def __init__(self):
        """Initialize the message analyzer with OpenAI API"""
        self.client = openai.OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
        
    def analyze_messages(self, days_back: int = 1) -> Dict[str, Any]:
        """
        Analyze messages from the last N days and extract actionable items
        
        Args:
            days_back: Number of days to look back for messages (default: 1)
            
        Returns:
            Dictionary with analysis results
        """
        try:
            # Calculate date range
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=days_back)
            
            # Get unprocessed messages from the specified time range
            messages = Message.query.filter(
                Message.timestamp >= start_date,
                Message.timestamp <= end_date,
                Message.processed == False
            ).all()
            
            if not messages:
                logger.info(f"No unprocessed messages found in the last {days_back} days")
                return {
                    'processed_count': 0,
                    'actionables_extracted': 0,
                    'messages_analyzed': 0
                }
            
            logger.info(f"Analyzing {len(messages)} messages from the last {days_back} days")
            
            actionables_count = 0
            processed_count = 0
            
            # Process messages in batches to avoid API limits
            batch_size = 10
            for i in range(0, len(messages), batch_size):
                batch = messages[i:i + batch_size]
                batch_actionables = self._analyze_message_batch(batch)
                actionables_count += len(batch_actionables)
                
                # Mark messages as processed
                for message in batch:
                    message.processed = True
                    processed_count += 1
                
                # Save actionables to database
                for actionable in batch_actionables:
                    db.session.add(actionable)
                
                db.session.commit()
                logger.info(f"Processed batch {i//batch_size + 1}, extracted {len(batch_actionables)} actionables")
            
            return {
                'processed_count': processed_count,
                'actionables_extracted': actionables_count,
                'messages_analyzed': len(messages)
            }
            
        except Exception as e:
            logger.error(f"Error analyzing messages: {str(e)}")
            db.session.rollback()
            raise
    
    def _analyze_message_batch(self, messages: List[Message]) -> List[ActionableItem]:
        """
        Analyze a batch of messages using OpenAI API
        
        Args:
            messages: List of Message objects to analyze
            
        Returns:
            List of ActionableItem objects
        """
        try:
            # Prepare messages for analysis
            message_texts = []
            for msg in messages:
                message_texts.append({
                    'id': msg.id,
                    'from': msg.from_user,
                    'to': msg.to_chat,
                    'text': msg.text,
                    'timestamp': msg.timestamp.isoformat()
                })
            
            # Create prompt for OpenAI
            prompt = self._create_analysis_prompt(message_texts)
            
            # Call OpenAI API
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert at analyzing team communication messages to extract actionable items. You identify tasks, deadlines, questions, and decisions that require follow-up."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.1,
                max_tokens=2000
            )
            
            # Parse response
            analysis_result = response.choices[0].message.content
            actionables = self._parse_analysis_result(analysis_result, messages)
            
            return actionables
            
        except Exception as e:
            logger.error(f"Error in batch analysis: {str(e)}")
            return []
    
    def _create_analysis_prompt(self, message_texts: List[Dict]) -> str:
        """Create a prompt for OpenAI analysis"""
        messages_json = json.dumps(message_texts, indent=2)
        
        prompt = f"""
Analyze the following team messages and extract actionable items. For each actionable item found, provide:

1. **item_type**: One of: "task", "deadline", "question", "decision"
2. **content**: Clear description of the actionable item
3. **priority**: One of: "low", "medium", "high" 
4. **assigned_to**: User ID if someone is specifically assigned (or null)
5. **due_date**: ISO format date if a deadline is mentioned (or null)
6. **message_id**: The ID of the source message

**Guidelines:**
- **Tasks**: Action items, todos, things that need to be done
- **Deadlines**: Time-sensitive items with specific dates/times
- **Questions**: Questions that need answers or clarification
- **Decisions**: Items requiring a decision or approval

**Priority Guidelines:**
- **High**: Urgent, blocking, or time-sensitive items
- **Medium**: Important but not urgent items  
- **Low**: Nice-to-have or informational items

**Messages to analyze:**
{messages_json}

**Response format (JSON array):**
```json
[
  {{
    "message_id": 123,
    "item_type": "task",
    "content": "Update the project documentation",
    "priority": "medium",
    "assigned_to": "u:user123",
    "due_date": "2024-01-15T17:00:00"
  }}
]
```

Only return the JSON array, no other text.
"""
        return prompt
    
    def _parse_analysis_result(self, analysis_result: str, messages: List[Message]) -> List[ActionableItem]:
        """
        Parse the OpenAI analysis result and create ActionableItem objects
        
        Args:
            analysis_result: JSON string from OpenAI
            messages: Original messages for reference
            
        Returns:
            List of ActionableItem objects
        """
        actionables = []
        
        try:
            # Extract JSON from the response
            json_start = analysis_result.find('[')
            json_end = analysis_result.rfind(']') + 1
            
            if json_start == -1 or json_end == 0:
                logger.warning("No JSON array found in analysis result")
                return actionables
            
            json_str = analysis_result[json_start:json_end]
            parsed_items = json.loads(json_str)
            
            # Create message ID lookup
            message_lookup = {msg.id: msg for msg in messages}
            
            for item_data in parsed_items:
                try:
                    message_id = item_data.get('message_id')
                    if message_id not in message_lookup:
                        logger.warning(f"Message ID {message_id} not found in batch")
                        continue
                    
                    # Parse due date if provided
                    due_date = None
                    if item_data.get('due_date'):
                        try:
                            due_date = datetime.fromisoformat(item_data['due_date'].replace('Z', '+00:00'))
                        except ValueError:
                            logger.warning(f"Invalid due date format: {item_data.get('due_date')}")
                    
                    # Create ActionableItem
                    actionable = ActionableItem(
                        message_id=message_id,
                        item_type=item_data.get('item_type', 'task'),
                        content=item_data.get('content', ''),
                        priority=item_data.get('priority', 'medium'),
                        assigned_to=item_data.get('assigned_to'),
                        due_date=due_date
                    )
                    
                    actionables.append(actionable)
                    
                except Exception as e:
                    logger.error(f"Error parsing actionable item: {str(e)}")
                    continue
            
            logger.info(f"Successfully parsed {len(actionables)} actionable items")
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON from analysis result: {str(e)}")
            logger.debug(f"Analysis result: {analysis_result}")
        except Exception as e:
            logger.error(f"Error parsing analysis result: {str(e)}")
        
        return actionables
    
    def analyze_single_message(self, message: Message) -> List[ActionableItem]:
        """
        Analyze a single message for actionable items
        
        Args:
            message: Message object to analyze
            
        Returns:
            List of ActionableItem objects
        """
        return self._analyze_message_batch([message])


def run_daily_analysis():
    """
    Main function to run daily message analysis
    This function can be called by a scheduled task
    """
    try:
        analyzer = MessageAnalyzer()
        result = analyzer.analyze_messages(days_back=1)
        
        logger.info(f"Daily analysis completed: {result}")
        return result
        
    except Exception as e:
        logger.error(f"Daily analysis failed: {str(e)}")
        raise


if __name__ == "__main__":
    # Run analysis when script is executed directly
    run_daily_analysis()
