# Flock Message Analyzer

A comprehensive application that captures messages from Flock channels in real-time and uses AI to extract actionable items such as tasks, deadlines, questions, and decisions.

## Features

- **Real-time Message Capture**: Uses Flock outgoing webhooks to capture messages as they are sent
- **AI-Powered Analysis**: Leverages OpenAI GPT-4o-mini to intelligently extract actionable items
- **Smart Classification**: Automatically categorizes items as tasks, deadlines, questions, or decisions
- **Priority Assessment**: Assigns priority levels (high, medium, low) based on content analysis
- **Web Dashboard**: Modern, responsive interface for monitoring and management
- **Scheduled Processing**: Automated daily analysis with cron job integration
- **RESTful API**: Complete API for integration with other tools

## Architecture

```
Flock Channel → Outgoing Webhook → Flask App → SQLite Database
                                      ↓
OpenAI API ← Message Analyzer ← Scheduled Task (Daily 9 AM)
     ↓
Actionable Items → Web Dashboard
```

## Quick Start

### 1. Prerequisites

- Python 3.11+
- OpenAI API key
- Flock team with admin access

### 2. Installation

```bash
# Clone or download the application
cd flock_message_analyzer

# Activate virtual environment
source venv/bin/activate

# Install dependencies (already included)
pip install -r requirements.txt
```

### 3. Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit .env file and add your OpenAI API key
OPENAI_API_KEY=your_openai_api_key_here
```

### 4. Run the Application

```bash
# Start the Flask application
python src/main.py
```

The application will be available at `http://localhost:5000`

### 5. Configure Flock Webhook

1. Go to [Flock Developer Dashboard](https://dev.flock.com)
2. Sign in with your Flock account
3. Click "Webhooks" → "Add an Outgoing Webhook"
4. Set the callback URL to: `http://your-server:5000/api/flock-webhook`
5. Select the channels you want to monitor
6. Save the webhook configuration

## API Endpoints

### Webhook
- `POST /api/flock-webhook` - Receives messages from Flock

### Messages
- `GET /api/messages` - Retrieve stored messages
- `GET /api/messages?processed=false` - Get unprocessed messages only

### Actionable Items
- `GET /api/actionables` - Get all actionable items
- `GET /api/actionables?status=open` - Filter by status
- `GET /api/actionables/stats` - Get statistics
- `PUT /api/actionables/<id>` - Update an actionable item

### Analysis
- `POST /api/analyze/daily` - Run daily analysis (last 24 hours)
- `POST /api/analyze?days_back=3` - Custom analysis for N days
- `GET /api/analyze/status` - Get processing status

### Health Check
- `GET /api/health` - Application health check

## Scheduled Tasks

The application includes automated daily analysis:

- **Schedule**: Every day at 9:00 AM
- **Function**: Processes unprocessed messages from the last 24 hours
- **Logging**: Results logged to `logs/daily_analysis.log`

### Manual Execution

```bash
# Run daily analysis manually
python daily_analysis.py
```

## Database Schema

### Messages Table
- `id` - Primary key
- `message_id` - Flock message ID (unique)
- `from_user` - Sender user ID
- `to_chat` - Recipient chat/group ID
- `text` - Message content
- `message_type` - Message type (default: 'message')
- `timestamp` - When message was received
- `processed` - Whether message has been analyzed

### ActionableItems Table
- `id` - Primary key
- `message_id` - Foreign key to Messages
- `item_type` - Type: 'task', 'deadline', 'question', 'decision'
- `content` - Description of the actionable item
- `priority` - Priority: 'low', 'medium', 'high'
- `due_date` - Extracted due date (if any)
- `assigned_to` - User ID if assigned
- `status` - Status: 'open', 'in_progress', 'completed'
- `created_at` - When item was extracted

## AI Analysis

The system uses OpenAI GPT-4o-mini to analyze messages and extract:

- **Tasks**: Action items that need to be completed
- **Deadlines**: Time-sensitive items with specific dates
- **Questions**: Items requiring answers or clarification  
- **Decisions**: Items requiring decisions or approvals

Each item is assigned:
- **Priority Level**: Based on urgency and importance
- **Due Date**: Extracted from natural language
- **Assignment**: If a specific person is mentioned

## Web Dashboard

The web interface provides:

- **Statistics Overview**: Message counts and processing rates
- **Recent Messages**: View captured messages with processing status
- **Actionable Items**: Browse and filter extracted items
- **Analysis Controls**: Trigger manual analysis
- **Webhook Configuration**: Setup instructions and testing

## Deployment

### Production Deployment

1. **Environment Setup**:
   ```bash
   # Set production environment variables
   export FLASK_ENV=production
   export OPENAI_API_KEY=your_key
   ```

2. **Use Production WSGI Server**:
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:5000 src.main:app
   ```

3. **Configure Reverse Proxy** (nginx example):
   ```nginx
   server {
       listen 80;
       server_name your-domain.com;
       
       location / {
           proxy_pass http://127.0.0.1:5000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
       }
   }
   ```

### Cloud Deployment

The application can be deployed to:
- **Heroku**: Use the included `requirements.txt`
- **AWS EC2**: Standard Flask deployment
- **Google Cloud Run**: Containerized deployment
- **DigitalOcean App Platform**: Direct from repository

## Troubleshooting

### Common Issues

1. **Webhook not receiving messages**:
   - Check Flock webhook configuration
   - Verify callback URL is accessible
   - Check application logs

2. **Analysis failing**:
   - Verify OpenAI API key is set
   - Check API quota and billing
   - Review error logs in `logs/daily_analysis.log`

3. **Database errors**:
   - Ensure write permissions to database directory
   - Check SQLite file permissions

### Logs

- Application logs: Console output when running Flask
- Analysis logs: `logs/daily_analysis.log`
- Webhook logs: Included in application logs

## Security Considerations

- **API Keys**: Store in environment variables, never commit to code
- **Webhook Security**: Verify webhook tokens in production
- **Database**: Use proper database permissions
- **HTTPS**: Use HTTPS in production for webhook endpoints

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is licensed under the MIT License.

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review application logs
3. Open an issue with detailed error information
