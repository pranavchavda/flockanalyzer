#!/usr/bin/env python3
"""
Daily Analysis Script for Flock Message Analyzer

This script runs the daily message analysis and can be executed by cron or other schedulers.
It sets up the Flask application context and runs the analysis.
"""

import os
import sys
import logging
from datetime import datetime

# Add the project root to Python path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(project_root, 'logs', 'daily_analysis.log')),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

def main():
    """Main function to run daily analysis"""
    try:
        logger.info("Starting daily analysis...")
        
        # Import Flask app and analyzer
        from src.main import app
        from src.analyzer import run_daily_analysis
        
        # Run analysis within Flask application context
        with app.app_context():
            result = run_daily_analysis()
            
        logger.info(f"Daily analysis completed successfully: {result}")
        
        # Log summary
        logger.info(f"Messages analyzed: {result.get('messages_analyzed', 0)}")
        logger.info(f"Actionables extracted: {result.get('actionables_extracted', 0)}")
        logger.info(f"Messages processed: {result.get('processed_count', 0)}")
        
        return 0
        
    except Exception as e:
        logger.error(f"Daily analysis failed: {str(e)}", exc_info=True)
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
