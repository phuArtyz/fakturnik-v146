#!/usr/bin/env python3

import os
import sys
import json
import glob

# Add the project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from services.ai_service import AIService

def refresh_all_cache_files():
    """Refresh all existing cache files with the new Context7 sugestie"""
    
    ai_service = AIService()
    cache_files = glob.glob("/tmp/dropzone_data_*.json")
    
    print(f"🔄 Found {len(cache_files)} cache files to refresh with Context7 sugestie")
    
    for cache_file in cache_files:
        try:
            # Read existing cache file
            with open(cache_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            file_id = data.get('file_id', 'unknown')
            text = data.get('extracted_text', '')
            
            if not text:
                print(f"⚠️ No extracted text in {file_id}, skipping")
                continue
            
            print(f"\n🔄 Processing {file_id}...")
            
            # Reprocess with enhanced AI service
            ai_result = ai_service.analyze_invoice_text(text)
            
            if ai_result and 'sugestie' in ai_result:
                # Update the cache file with new sugestie
                data['ai_data']['sugestie'] = ai_result['sugestie']
                
                # Write back to cache file
                with open(cache_file, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                
                print(f"✅ Added sugestie to {file_id}: {ai_result['sugestie']['kategoria']} ({ai_result['sugestie']['confidence']:.1f} confidence)")
            else:
                print(f"❌ No sugestie generated for {file_id}")
                
        except Exception as e:
            print(f"❌ Error processing {cache_file}: {e}")
    
    print(f"\n🎉 Finished refreshing cache files with Context7 sugestie!")

if __name__ == "__main__":
    refresh_all_cache_files()