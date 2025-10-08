from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
import jwt
from datetime import datetime, timedelta
import os
from auth_service import create_auth_service

app = Flask(__name__)
CORS(app)

# Keycloak configuration
KEYCLOAK_URL = os.getenv('KEYCLOAK_URL', 'http://localhost:8080')
KEYCLOAK_REALM = os.getenv('KEYCLOAK_REALM', 'selfservices-app')
KEYCLOAK_CLIENT_ID = os.getenv('KEYCLOAK_CLIENT_ID', 'selfservices-client')
KEYCLOAK_CLIENT_SECRET = os.getenv('KEYCLOAK_CLIENT_SECRET', 'your-client-secret')

auth_service = create_auth_service()

@app.route('/auth/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')

        success, auth_data, error = auth_service.authenticate_user(username, password)
        if success:
            return jsonify({
                'access_token': auth_data['tokens'].access_token,
                'refresh_token': auth_data['tokens'].refresh_token,
                'expires_in': auth_data['tokens'].expires_in,
                'user': {
                    'id': auth_data['user'].id,
                    'username': auth_data['user'].username,
                    'email': auth_data['user'].email,
                    'firstName': auth_data['user'].first_name,
                    'lastName': auth_data['user'].last_name,
                    'roles': auth_data['user'].roles,
                    'permissions': auth_data['user'].permissions
                }
            })
        
        return jsonify({'error': 'Invalid credentials'}), 401
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/auth/refresh', methods=['POST'])
def refresh_token():
    try:
        data = request.get_json()
        refresh_token = data.get('refresh_token')
        
        token_url = f"{KEYCLOAK_URL}/realms/{KEYCLOAK_REALM}/protocol/openid-connect/token"
        
        token_data = {
            'grant_type': 'refresh_token',
            'client_id': KEYCLOAK_CLIENT_ID,
            'client_secret': KEYCLOAK_CLIENT_SECRET,
            'refresh_token': refresh_token
        }
        
        response = requests.post(token_url, data=token_data)
        
        if response.status_code == 200:
            token_response = response.json()
            return jsonify(token_response), 200
        
        return jsonify({'error': 'Invalid refresh token'}), 401
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/auth/logout', methods=['POST'])
def logout():
    try:
        # Perform logout logic here
        return jsonify({'message': 'Logged out successfully'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/form-config/<form_id>', methods=['GET'])
def get_form_config(form_id):
    # Example form configuration
    form_configs = {
        'user-profile': {
            'id': 'user-profile',
            'title': 'User Profile',
            'description': 'Update your profile information',
            'fields': [
                {
                    'key': 'firstName',
                    'type': 'text',
                    'label': 'First Name',
                    'required': True,
                    'order': 1
                },
                {
                    'key': 'lastName',
                    'type': 'text',
                    'label': 'Last Name',
                    'required': True,
                    'order': 2
                },
                {
                    'key': 'email',
                    'type': 'email',
                    'label': 'Email',
                    'required': True,
                    'order': 3
                }
            ],
            'submitUrl': '/api/users/profile',
            'method': 'PUT'
        }
    }
    
    config = form_configs.get(form_id)
    if config:
        return jsonify(config), 200
    return jsonify({'error': 'Form config not found'}), 404

@app.route('/api/menu-config', methods=['GET'])
def get_menu_config():
    menu_config = {
        'items': [
            {
                'id': 'dashboard',
                'label': 'Dashboard',
                'icon': 'bi-house',
                'route': '/dashboard',
                'order': 1
            },
            {
                'id': 'users',
                'label': 'Users',
                'icon': 'bi-people',
                'permissions': ['user.read'],
                'order': 2,
                'children': [
                    {
                        'id': 'users-list',
                        'label': 'User List',
                        'route': '/users',
                        'order': 1
                    },
                    {
                        'id': 'users-create',
                        'label': 'Create User',
                        'route': '/users/create',
                        'permissions': ['user.create'],
                        'order': 2
                    }
                ]
            },
            {
                'id': 'settings',
                'label': 'Settings',
                'icon': 'bi-gear',
                'route': '/settings',
                'order': 3
            }
        ]
    }
    
    return jsonify(menu_config), 200

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=8000)