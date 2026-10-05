
import os
import sys
from config import Config

def main():
    print("=" * 60)
    print("   Royal Elegance Hair & Beauty - Management System")
    print("=" * 60)
    
    # Check if database exists, if not seed it automatically
    if not os.path.exists(Config.DATABASE):
        print("[*] Database not found. Creating and seeding initial salon data...")
        from seed import seed_database
        seed_database()
        print("[+] Database initialized successfully.")
    else:
        print("[+] Database connected:", Config.DATABASE)

    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        local_ip = s.getsockname()[0]
        s.close()
    except Exception:
        local_ip = '127.0.0.1'

    print(f"\n[+] Local PC Access:    http://127.0.0.1:5000")
    print(f"[+] Mobile Phone (APK): http://{local_ip}:5000")
    print("\nDefault Login Credentials:")
    print("  Administrator:  admin / admin123")
    print("  Receptionist:   reception / reception123")
    print("=" * 60)
    print("[+] On phone: Open the mobile URL above, then tap 'Install App' or 'Add to Home Screen'!")
    print("=" * 60)
    
    from app import app
    app.run(host='0.0.0.0', port=5000, debug=True)

if __name__ == '__main__':
    main()
