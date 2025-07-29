#!/usr/bin/env python3
# Update existing agents to have billingMode field

from services.system_memory import get_system_memory

def update_agents_billing_mode():
    """Add billingMode field to all existing agents"""
    memory = get_system_memory()
    agents = memory.get_ajenci()
    
    updated_count = 0
    for agent in agents:
        if 'billingMode' not in agent:
            agent['billingMode'] = 'separate'  # Default value
            updated_count += 1
    
    if updated_count > 0:
        memory.save_memory()
        print(f"✅ Updated {updated_count} agents with default billingMode='separate'")
    else:
        print("✅ All agents already have billingMode field")
    
    # Verify
    agents = memory.get_ajenci()
    billing_modes = [agent.get('billingMode', 'MISSING') for agent in agents]
    print(f"📊 Billing modes: {set(billing_modes)}")

if __name__ == '__main__':
    update_agents_billing_mode()