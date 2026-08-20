import os
import json
import io
from flask import Flask, request, jsonify
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload

app = Flask(__name__)

SCOPES = ['https://www.googleapis.com/auth/drive']
service_account_info = json.loads(os.environ.get('SERVICE_ACCOUNT_JSON'))
FOLDER_ID = os.environ.get('DRIVE_FOLDER_ID')

creds = service_account.Credentials.from_service_account_info(
    service_account_info, scopes=SCOPES
)
drive_service = build('drive', 'v3', credentials=creds)

@app.route('/', methods=['GET'])
def health_check():
    return jsonify({'status': 'online', 'message': 'APEX Google Drive Proxy is Running'}), 200

@app.route('/upload', methods=['POST'])
def upload_file():
    try:
        if 'file' not in request.files:
            return jsonify({'status': 'error', 'message': 'No file provided'}), 400
        
        uploaded_file = request.files['file']
        file_name = request.form.get('filename', uploaded_file.filename)
        
        file_stream = io.BytesIO(uploaded_file.read())
        media = MediaIoBaseUpload(file_stream, mimetype=uploaded_file.content_type, resumable=True)
        
        file_metadata = {
            'name': file_name,
            'parents': [FOLDER_ID]
        }
        
        gfile = drive_service.files().create(
            body=file_metadata,
            media_body=media,
            fields='id'
        ).execute()
        
        file_id = gfile.get('id')
        
        drive_service.permissions().create(
            fileId=file_id,
            body={'role': 'reader', 'type': 'anyone'}
        ).execute()
        
        return jsonify({
            'status': 'success',
            'file_id': file_id,
            'view_url': f'https://lh3.googleusercontent.com/d/{file_id}'
        }), 200

    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
