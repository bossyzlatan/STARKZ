#!/usr/bin/env python3
"""
Fix proxy database - clear corrupted proxies and validate format.
Run this on your Linux machine: python3 fix_proxies.py
"""
import sys
import re
sys.path.insert(0, '/home/btcbuoy/Desktop/lanxochk')

from database import get_db_connection, clear_global_proxies, add_global_proxy, get_global_proxies

def is_valid_proxy_format(proxy: str) -> bool:
    """Check if proxy string has a valid format."""
    if not proxy or not proxy.strip():
        return False
    proxy = proxy.strip()
    
    # Must have host:port at minimum
    if proxy.startswith(('http://', 'https://')):
        return '@' in proxy or ':' in proxy.split('://')[-1]
    if '@' in proxy and ':' in proxy.split('@')[-1]:
        return True
    if ':' in proxy and '@' not in proxy:
        parts = proxy.split(':')
        return len(parts) >= 2 and parts[-1].isdigit()
    return False

def normalize_proxy(proxy: str) -> str:
    """Normalize proxy to standard format."""
    if not proxy or not proxy.strip():
        return ""
    proxy = proxy.strip()
    
    # If proxy contains multiple proxies, take only the first valid one
    if ' ' in proxy or ',' in proxy:
        for part in re.split(r'[\s,]+', proxy):
            part = part.strip()
            if part and is_valid_proxy_format(part):
                proxy = part
                break
    
    if proxy.startswith(('http://', 'https://')):
        return proxy
    if proxy.startswith('socks5://'):
        return 'http://' + proxy[9:]
    if '@' in proxy and ':' in proxy.split('@')[0]:
        return f'http://{proxy}'
    
    parts = proxy.split()
    if len(parts) == 4:
        user, pwd, host, port = parts
        return f'http://{user}:{pwd}@{host}:{port}'
    
    if ':' in proxy and '@' not in proxy:
        parts = proxy.split(':')
        if len(parts) == 2 and parts[1].isdigit():
            return f'http://{proxy}'
    
    return f'http://{proxy}'

def main():
    print("=== Proxy Database Fix ===")
    
    # Get current proxies
    proxies = get_global_proxies()
    print(f"Found {len(proxies)} proxies in database:")
    for i, p in enumerate(proxies):
        print(f"  {i+1}. {p[:80]}...")
    
    # Validate and normalize
    valid_proxies = []
    for p in proxies:
        if is_valid_proxy_format(p):
            normalized = normalize_proxy(p)
            if normalized and normalized not in valid_proxies:
                valid_proxies.append(normalized)
                print(f"  ✓ Valid: {normalized[:80]}")
            else:
                print(f"  ✗ Invalid (normalization failed): {p[:80]}")
        else:
            print(f"  ✗ Invalid format: {p[:80]}")
    
    print(f"\nValid proxies after filtering: {len(valid_proxies)}")
    
    # Clear and re-add
    if valid_proxies:
        confirm = input("Clear database and re-add valid proxies? (y/n): ")
        if confirm.lower() == 'y':
            cleared = clear_global_proxies()
            print(f"Cleared {cleared} proxies from database")
            
            for p in valid_proxies:
                # Convert back to db_format for storage
                if p.startswith('http://'):
                    p = p[7:]
                elif p.startswith('https://'):
                    p = p[8:]
                
                if '@' in p:
                    auth, hostport = p.split('@', 1)
                    if ':' in auth:
                        user, pwd = auth.split(':', 1)
                        host, port = hostport.split(':', 1)
                        db_format = f"{user} {pwd} {host} {port}"
                    else:
                        print(f"  ✗ Skipping invalid auth format: {p}")
                        continue
                else:
                    host, port = p.split(':', 1)
                    db_format = f"{host} {port}"
                
                result = add_global_proxy(db_format)
                print(f"  Added {db_format}: {result}")
            
            # Verify
            final = get_global_proxies()
            print(f"\nFinal proxies in database: {len(final)}")
            for p in final:
                print(f"  - {p}")
        else:
            print("Cancelled.")
    else:
        print("No valid proxies to add!")

if __name__ == "__main__":
    main()