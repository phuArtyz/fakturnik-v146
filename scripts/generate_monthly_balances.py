#!/usr/bin/env python3
# 🗓️ Monthly Balance Generation Script
# Runs on 20th of each month to generate balances for previous period
# Fakturnik v1.45 - Automated Balance System

import sys
import os
import logging
from datetime import datetime

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.billing_service_v2 import get_billing_service_v2

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/Users/mafinus/Documents/Fakturnik/Fakturnik-v1.45-clean/logs/monthly_balances.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

def should_generate_today() -> bool:
    """Check if balances should be generated today (20th of month)"""
    today = datetime.now()
    return today.day == 20

def generate_monthly_balances():
    """Generate monthly balances for previous completed period"""
    try:
        logger.info("🚀 Starting monthly balance generation...")
        
        # Check if today is the 20th
        if not should_generate_today():
            today = datetime.now()
            logger.info(f"❌ Monthly generation only runs on 20th of month (today is {today.day})")
            return False
        
        # Get billing service
        billing_service = get_billing_service_v2()
        
        # Get previous completed period
        available_periods = billing_service.get_available_periods()
        if len(available_periods) < 2:
            logger.error("❌ Not enough historical periods available")
            return False
        
        # Use second period (previous completed period)  
        previous_period = available_periods[1] if len(available_periods) > 1 else available_periods[0]
        logger.info(f"📊 Generating balances for period: {previous_period}")
        
        # Calculate balances for all active agents
        result = billing_service.calculate_period_balances(previous_period, force_recalculate=True)
        
        if result['success']:
            summary = result['summary']
            logger.info(f"✅ Monthly balance generation completed successfully!")
            logger.info(f"   Period: {previous_period}")
            logger.info(f"   Agents processed: {summary['total_agents']}")
            logger.info(f"   Total revenue: {summary['total_revenue']:.2f} PLN")
            logger.info(f"   Total costs: {summary['total_costs']:.2f} PLN") 
            logger.info(f"   Total balance: {summary['total_balance']:.2f} PLN")
            logger.info(f"   Positive balances: {summary['agents_with_positive_balance']}")
            logger.info(f"   Negative balances: {summary['agents_with_negative_balance']}")
            
            # Store results for later processing (PDF generation, emails, etc.)
            store_monthly_results(previous_period, result)
            
            # Check for missing revenue and send reminders
            check_and_send_reminders(billing_service, previous_period)
            
            return True
        else:
            logger.error(f"❌ Balance generation failed: {result.get('error', 'Unknown error')}")
            return False
            
    except Exception as e:
        logger.error(f"❌ Monthly balance generation error: {e}")
        return False

def store_monthly_results(period: str, result_data: dict):
    """Store monthly balance results for PDF generation and reporting"""
    try:
        import json
        from datetime import datetime
        
        # Create results directory if not exists
        results_dir = "/Users/mafinus/Documents/Fakturnik/Fakturnik-v1.45-clean/data/monthly_balances"
        os.makedirs(results_dir, exist_ok=True)
        
        # Save results to file with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{results_dir}/balance_{period.replace('.', '_').replace('-', '_to_')}_{timestamp}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(result_data, f, indent=2, ensure_ascii=False, default=str)
        
        logger.info(f"💾 Stored monthly results: {filename}")
        
        # TODO: Generate PDF reports
        # TODO: Send email notifications
        # TODO: Update agent dashboards
        
    except Exception as e:
        logger.error(f"❌ Error storing monthly results: {e}")

def check_and_send_reminders(billing_service, period: str):
    """Check for agents with missing revenue and send reminders"""
    try:
        # Get agents with zero revenue
        agents = billing_service.get_all_agents_with_business_units()
        missing_revenue_agents = []
        
        for agent_id, agent in agents.items():
            if not agent['active'] or not agent['business_units']:
                continue
                
            # Calculate balance to check revenue
            balance_result = billing_service.calculate_agent_balance(agent_id, period)
            if 'error' in balance_result:
                continue
                
            # Check if agent has zero revenue
            if balance_result['total_revenue'] == 0:
                missing_revenue_agents.append({
                    'agent_id': agent_id,
                    'agent_name': agent['full_name'],
                    'email': agent['email'],
                    'business_units_count': len(agent['business_units'])
                })
        
        if missing_revenue_agents:
            logger.warning(f"📧 Found {len(missing_revenue_agents)} agents with missing revenue:")
            for agent in missing_revenue_agents:
                logger.warning(f"   - {agent['agent_name']} ({agent['email']}) - {agent['business_units_count']} podmiotów")
            
            # TODO: Send email reminders
            # TODO: Create dashboard notifications
        else:
            logger.info("✅ All agents have revenue entries for the period")
        
    except Exception as e:
        logger.error(f"❌ Error checking revenue reminders: {e}")

def main():
    """Main entry point"""
    logger.info("=" * 80)
    logger.info("🏢 FAKTURNIK - MONTHLY BALANCE GENERATION")
    logger.info(f"📅 Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 80)
    
    success = generate_monthly_balances()
    
    if success:
        logger.info("🎉 Monthly balance generation completed successfully")
        sys.exit(0)
    else:
        logger.error("💥 Monthly balance generation failed")
        sys.exit(1)

if __name__ == "__main__":
    main()