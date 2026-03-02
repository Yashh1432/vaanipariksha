"""
VaaniPariksha -- Application entry point.
"""
import os
from backend.app import create_app

app = create_app('development')

if __name__ == '__main__':
    use_ssl = os.environ.get('USE_SSL', '').lower() == 'true'

    print("============================================================")
    print("  VaaniPariksha -- Voice-Based Examination Platform")
    print("============================================================")
    scheme = "https" if use_ssl else "http"
    print(f"  Server running at: {scheme}://localhost:5000")
    print(f"  Upload page:       {scheme}://localhost:5000/")
    print(f"  Admin dashboard:   {scheme}://localhost:5000/dashboard")
    print("============================================================\n")

    if use_ssl:
        # Optional: self-signed HTTPS for non-localhost environments
        app.run(host='0.0.0.0', port=5000, ssl_context='adhoc', debug=True)
    else:
        # Plain HTTP on localhost (still considered secure for microphone access)
        app.run(host='0.0.0.0', port=5000, debug=True)
