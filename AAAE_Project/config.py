import os
import json

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

SECRET_KEY = 'aaae-college-project-secret-key'
DATABASE = os.path.join(BASE_DIR, 'database', 'database.db')
CLIENT_SECRET_FILE = os.path.join(BASE_DIR, 'client_secret.json')

GOOGLE_CLIENT_ID = None
GOOGLE_CLIENT_SECRET = None

# Read the Google client id and secret from client_secret.json
try:
    with open(CLIENT_SECRET_FILE) as f:
        data = json.load(f)
    info = data.get('web') or data.get('installed')
    GOOGLE_CLIENT_ID = info['client_id']
    GOOGLE_CLIENT_SECRET = info['client_secret']
except (FileNotFoundError, KeyError, TypeError, ValueError):
    print('Warning: could not read client_secret.json. Google login will not work.')