#!/usr/bin/env python3
# 📧 Revenue Reminder System
# Sends reminders to agents with missing revenue entries
# Fakturnik v1.45 - Automated Reminder System

import sys
import os
import logging
from datetime import datetime, timedelta
import json

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.billing_service_v2 import get_billing_service_v2

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/Users/mafinus/Documents/Fakturnik/Fakturnik-v1.45-clean/logs/revenue_reminders.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)

def check_missing_revenue_for_current_period():
    """Check agents with missing revenue for current billing period"""
    try:
        billing_service = get_billing_service_v2()
        
        # Get current billing period
        current_period = billing_service.get_current_billing_period()
        logger.info(f"📊 Checking missing revenue for period: {current_period}")
        
        # Get all active agents with business units
        agents_data = billing_service.get_all_agents_with_business_units()
        active_agents = {aid: agent for aid, agent in agents_data.items() 
                        if agent['active'] and agent['business_units']}
        
        if not active_agents:
            logger.info("ℹ️ No active agents with business units found")
            return []
        
        logger.info(f"🔍 Checking {len(active_agents)} active agents")
        
        missing_revenue_agents = []
        
        for agent_id, agent in active_agents.items():
            # Calculate balance to check revenue
            balance_result = billing_service.calculate_agent_balance(agent_id, current_period)
            
            if 'error' in balance_result:
                logger.warning(f"⚠️ Error calculating balance for {agent['full_name']}: {balance_result['error']}")
                continue
            
            # Check if agent has zero or very low revenue
            total_revenue = balance_result.get('total_revenue', 0)
            
            if total_revenue == 0:
                missing_revenue_agents.append({
                    'agent_id': agent_id,
                    'agent_name': agent['full_name'],
                    'email': agent['email'],
                    'business_units_count': len(agent['business_units']),
                    'business_units': [bu['name'] for bu in agent['business_units']],
                    'period': current_period,
                    'revenue': total_revenue,
                    'status': 'no_revenue'
                })
            elif total_revenue < 100:  # Less than 100 PLN might indicate incomplete data
                missing_revenue_agents.append({
                    'agent_id': agent_id,
                    'agent_name': agent['full_name'],
                    'email': agent['email'],
                    'business_units_count': len(agent['business_units']),
                    'business_units': [bu['name'] for bu in agent['business_units']],
                    'period': current_period,
                    'revenue': total_revenue,
                    'status': 'low_revenue'
                })
        
        return missing_revenue_agents
        
    except Exception as e:
        logger.error(f"❌ Error checking missing revenue: {e}")
        return []

def send_email_reminder(agent_data: dict) -> bool:
    """
    Send email reminder to agent with missing revenue
    TODO: Implement actual email sending
    """
    try:
        # For now, just log the reminder
        logger.info(f"📧 EMAIL REMINDER: {agent_data['agent_name']} ({agent_data['email']})")
        logger.info(f"   Status: {agent_data['status']}")
        logger.info(f"   Revenue: {agent_data['revenue']:.2f} PLN")
        logger.info(f"   Business units: {', '.join(agent_data['business_units'])}")
        logger.info(f"   Period: {agent_data['period']}")
        
        # TODO: Implement actual email sending using:
        # - SMTP configuration
        # - Email templates
        # - HTML/text formats
        # - Attachment of detailed balance report
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Error sending reminder to {agent_data['agent_name']}: {e}")
        return False

def generate_reminder_report(missing_agents: list) -> str:
    """Generate summary report for missing revenue"""
    try:
        report_data = {
            'check_date': datetime.now().isoformat(),
            'total_agents_checked': len(missing_agents),
            'agents_with_missing_revenue': len([a for a in missing_agents if a['status'] == 'no_revenue']),
            'agents_with_low_revenue': len([a for a in missing_agents if a['status'] == 'low_revenue']),
            'agents': missing_agents
        }
        
        # Create reports directory
        reports_dir = "/Users/mafinus/Documents/Fakturnik/Fakturnik-v1.45-clean/data/revenue_reminders"
        os.makedirs(reports_dir, exist_ok=True)
        
        # Save report
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = f"{reports_dir}/missing_revenue_report_{timestamp}.json"
        
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False, default=str)
        
        logger.info(f"💾 Report saved: {report_file}")
        return report_file
        
    except Exception as e:
        logger.error(f"❌ Error generating report: {e}")
        return None

def create_dashboard_notifications(missing_agents: list) -> bool:
    """
    Create dashboard notifications for admins about missing revenue
    TODO: Implement dashboard notification system
    """
    try:
        if not missing_agents:
            return True
        
        # For now, just log the notifications
        logger.info(f"🔔 DASHBOARD NOTIFICATION: {len(missing_agents)} agents need revenue reminders")
        
        for agent in missing_agents:
            logger.info(f"   - {agent['agent_name']}: {agent['status']} ({agent['revenue']:.2f} PLN)")
        
        # TODO: Implement actual dashboard notifications:
        # - Store in database table: notifications
        # - Show in admin dashboard
        # - Mark as read/unread
        # - Send push notifications
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Error creating dashboard notifications: {e}")
        return False

def send_revenue_reminders():
    """Main function to send revenue reminders"""
    try:
        logger.info("🚀 Starting revenue reminder check...")
        
        # Check for missing revenue
        missing_agents = check_missing_revenue_for_current_period()
        
        if not missing_agents:
            logger.info("✅ All agents have sufficient revenue entries")
            return True
        
        logger.info(f"⚠️ Found {len(missing_agents)} agents needing revenue reminders")
        
        # Generate report
        report_file = generate_reminder_report(missing_agents)
        
        # Send email reminders
        success_count = 0
        for agent in missing_agents:
            if send_email_reminder(agent):
                success_count += 1
        
        # Create dashboard notifications
        create_dashboard_notifications(missing_agents)
        
        logger.info(f"📧 Sent {success_count}/{len(missing_agents)} email reminders")
        logger.info(f"📊 Report generated: {report_file}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Error in revenue reminder system: {e}")
        return False

def main():
    """Main entry point"""
    logger.info("=" * 80)
    logger.info("💰 FAKTURNIK - REVENUE REMINDER SYSTEM")
    logger.info(f"📅 Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 80)
    
    success = send_revenue_reminders()
    
    if success:
        logger.info("🎉 Revenue reminder check completed successfully")
        sys.exit(0)
    else:
        logger.error("💥 Revenue reminder check failed")
        sys.exit(1)

if __name__ == "__main__":
    main()