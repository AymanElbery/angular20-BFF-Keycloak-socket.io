"""
Authentication Service Module

This module provides authentication services using Keycloak as the identity provider.
It handles user authentication, token management, and user profile operations.

Author: AymanElbery
Created: 2025-10-08
"""

import requests
import jwt
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple, Any
from dataclasses import dataclass
from urllib.parse import urljoin
import os

# Configure logging
logger = logging.getLogger(__name__)

@dataclass
class KeycloakConfig:
    """Keycloak configuration data class"""
    url: str
    realm: str
    client_id: str
    client_secret: str
    admin_username: Optional[str] = None
    admin_password: Optional[str] = None

@dataclass
class UserProfile:
    """User profile data class"""
    id: str
    username: str
    email: str
    first_name: str
    last_name: str
    roles: list
    permissions: list
    enabled: bool = True
    email_verified: bool = False
    created_timestamp: Optional[int] = None

@dataclass
class AuthTokens:
    """Authentication tokens data class"""
    access_token: str
    refresh_token: str
    expires_in: int
    refresh_expires_in: int
    token_type: str = "Bearer"

class KeycloakAuthService:
    """
    Keycloak Authentication Service
    
    Provides methods for user authentication, token management,
    and user profile operations using Keycloak as the identity provider.
    """
    
    def __init__(self, config: KeycloakConfig):
        """
        Initialize the Keycloak Authentication Service
        
        Args:
            config (KeycloakConfig): Keycloak configuration object
        """
        self.config = config
        self.base_url = urljoin(config.url, f"/realms/{config.realm}/protocol/openid-connect/")
        self.admin_base_url = urljoin(config.url, f"/admin/realms/{config.realm}/")
        self.session = requests.Session()
        
        # Set default timeout for all requests
        self.session.timeout = 30
        
        logger.info(f"KeycloakAuthService initialized for realm: {config.realm}")

    def authenticate_user(self, username: str, password: str) -> Tuple[bool, Optional[Dict], Optional[str]]:
        """
        Authenticate a user with Keycloak
        
        Args:
            username (str): User's username
            password (str): User's password
            
        Returns:
            Tuple[bool, Optional[Dict], Optional[str]]: Success status, auth data, error message
        """
        try:
            logger.info(f"Attempting authentication for user: {username}")
            
            token_url = urljoin(self.base_url, "token")
            
            token_data = {
                'grant_type': 'password',
                'client_id': self.config.client_id,
                'client_secret': self.config.client_secret,
                'username': username,
                'password': password,
                'scope': 'openid profile email'
            }
            
            response = self.session.post(token_url, data=token_data)
            
            if response.status_code == 200:
                token_response = response.json()
                
                # Get user profile information
                user_profile = self._get_user_profile(token_response['access_token'])
                
                if user_profile:
                    auth_data = {
                        'tokens': AuthTokens(
                            access_token=token_response['access_token'],
                            refresh_token=token_response['refresh_token'],
                            expires_in=token_response['expires_in'],
                            refresh_expires_in=token_response.get('refresh_expires_in', 1800)
                        ),
                        'user': user_profile
                    }
                    
                    logger.info(f"Authentication successful for user: {username}")
                    return True, auth_data, None
                else:
                    logger.error(f"Failed to retrieve user profile for: {username}")
                    return False, None, "Failed to retrieve user profile"
            
            elif response.status_code == 401:
                logger.warning(f"Authentication failed for user: {username} - Invalid credentials")
                return False, None, "Invalid username or password"
            
            else:
                logger.error(f"Authentication failed for user: {username} - Status: {response.status_code}")
                return False, None, f"Authentication service error: {response.status_code}"
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Network error during authentication for user {username}: {str(e)}")
            return False, None, "Authentication service unavailable"
        
        except Exception as e:
            logger.error(f"Unexpected error during authentication for user {username}: {str(e)}")
            return False, None, "Internal authentication error"

    def refresh_access_token(self, refresh_token: str) -> Tuple[bool, Optional[Dict], Optional[str]]:
        """
        Refresh an access token using a refresh token
        
        Args:
            refresh_token (str): The refresh token
            
        Returns:
            Tuple[bool, Optional[Dict], Optional[str]]: Success status, token data, error message
        """
        try:
            logger.info("Attempting token refresh")
            
            token_url = urljoin(self.base_url, "token")
            
            token_data = {
                'grant_type': 'refresh_token',
                'client_id': self.config.client_id,
                'client_secret': self.config.client_secret,
                'refresh_token': refresh_token
            }
            
            response = self.session.post(token_url, data=token_data)
            
            if response.status_code == 200:
                token_response = response.json()
                
                tokens = AuthTokens(
                    access_token=token_response['access_token'],
                    refresh_token=token_response.get('refresh_token', refresh_token),
                    expires_in=token_response['expires_in'],
                    refresh_expires_in=token_response.get('refresh_expires_in', 1800)
                )
                
                logger.info("Token refresh successful")
                return True, {'tokens': tokens}, None
            
            elif response.status_code == 400:
                logger.warning("Token refresh failed - Invalid refresh token")
                return False, None, "Invalid or expired refresh token"
            
            else:
                logger.error(f"Token refresh failed - Status: {response.status_code}")
                return False, None, f"Token refresh service error: {response.status_code}"
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Network error during token refresh: {str(e)}")
            return False, None, "Token refresh service unavailable"
        
        except Exception as e:
            logger.error(f"Unexpected error during token refresh: {str(e)}")
            return False, None, "Internal token refresh error"

    def logout_user(self, refresh_token: str) -> Tuple[bool, Optional[str]]:
        """
        Logout a user by invalidating their refresh token
        
        Args:
            refresh_token (str): The refresh token to invalidate
            
        Returns:
            Tuple[bool, Optional[str]]: Success status, error message
        """
        try:
            logger.info("Attempting user logout")
            
            logout_url = urljoin(self.base_url, "logout")
            
            logout_data = {
                'client_id': self.config.client_id,
                'client_secret': self.config.client_secret,
                'refresh_token': refresh_token
            }
            
            response = self.session.post(logout_url, data=logout_data)
            
            if response.status_code in [200, 204]:
                logger.info("User logout successful")
                return True, None
            else:
                logger.warning(f"Logout request failed with status: {response.status_code}")
                # Don't treat this as an error - token might already be invalid
                return True, None
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Network error during logout: {str(e)}")
            # Don't fail logout due to network issues
            return True, None
        
        except Exception as e:
            logger.error(f"Unexpected error during logout: {str(e)}")
            return True, None

    def validate_token(self, access_token: str) -> Tuple[bool, Optional[Dict], Optional[str]]:
        """
        Validate an access token and return user information
        
        Args:
            access_token (str): The access token to validate
            
        Returns:
            Tuple[bool, Optional[Dict], Optional[str]]: Success status, user data, error message
        """
        try:
            user_profile = self._get_user_profile(access_token)
            
            if user_profile:
                logger.debug("Token validation successful")
                return True, {'user': user_profile}, None
            else:
                logger.warning("Token validation failed - Invalid token")
                return False, None, "Invalid or expired token"
                
        except Exception as e:
            logger.error(f"Error during token validation: {str(e)}")
            return False, None, "Token validation error"

    def get_user_roles_and_permissions(self, access_token: str) -> Tuple[list, list]:
        """
        Extract user roles and permissions from access token
        
        Args:
            access_token (str): The access token
            
        Returns:
            Tuple[list, list]: User roles and permissions
        """
        try:
            # Decode token without verification for role extraction
            # In production, you should verify the token signature
            decoded_token = jwt.decode(access_token, options={"verify_signature": False})
            
            # Extract realm roles
            realm_access = decoded_token.get('realm_access', {})
            roles = realm_access.get('roles', [])
            
            # Extract resource access roles
            resource_access = decoded_token.get('resource_access', {})
            client_roles = resource_access.get(self.config.client_id, {}).get('roles', [])
            roles.extend(client_roles)
            
            # Extract permissions (custom claim)
            permissions = decoded_token.get('permissions', [])
            
            # Filter out default Keycloak roles
            filtered_roles = [role for role in roles if not role.startswith('default-roles-')]
            
            return filtered_roles, permissions
            
        except Exception as e:
            logger.error(f"Error extracting roles and permissions: {str(e)}")
            return [], []

    def _get_user_profile(self, access_token: str) -> Optional[UserProfile]:
        """
        Get user profile information using access token
        
        Args:
            access_token (str): The access token
            
        Returns:
            Optional[UserProfile]: User profile data or None if failed
        """
        try:
            userinfo_url = urljoin(self.base_url, "userinfo")
            headers = {'Authorization': f'Bearer {access_token}'}
            
            response = self.session.get(userinfo_url, headers=headers)
            
            if response.status_code == 200:
                user_info = response.json()
                
                # Extract roles and permissions
                roles, permissions = self.get_user_roles_and_permissions(access_token)
                
                user_profile = UserProfile(
                    id=user_info.get('sub'),
                    username=user_info.get('preferred_username'),
                    email=user_info.get('email', ''),
                    first_name=user_info.get('given_name', ''),
                    last_name=user_info.get('family_name', ''),
                    roles=roles,
                    permissions=permissions,
                    email_verified=user_info.get('email_verified', False)
                )
                
                return user_profile
            else:
                logger.error(f"Failed to get user profile - Status: {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting user profile: {str(e)}")
            return None

    def get_admin_token(self) -> Optional[str]:
        """
        Get admin access token for administrative operations
        
        Returns:
            Optional[str]: Admin access token or None if failed
        """
        if not self.config.admin_username or not self.config.admin_password:
            logger.error("Admin credentials not configured")
            return None
            
        try:
            token_url = urljoin(self.config.url, f"/realms/master/protocol/openid-connect/token")
            
            token_data = {
                'grant_type': 'password',
                'client_id': 'admin-cli',
                'username': self.config.admin_username,
                'password': self.config.admin_password
            }
            
            response = self.session.post(token_url, data=token_data)
            
            if response.status_code == 200:
                token_response = response.json()
                return token_response['access_token']
            else:
                logger.error(f"Failed to get admin token - Status: {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting admin token: {str(e)}")
            return None

    def create_user(self, user_data: Dict[str, Any], admin_token: str) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Create a new user in Keycloak
        
        Args:
            user_data (Dict[str, Any]): User creation data
            admin_token (str): Admin access token
            
        Returns:
            Tuple[bool, Optional[str], Optional[str]]: Success status, user ID, error message
        """
        try:
            users_url = urljoin(self.admin_base_url, "users")
            headers = {
                'Authorization': f'Bearer {admin_token}',
                'Content-Type': 'application/json'
            }
            
            keycloak_user_data = {
                'username': user_data['username'],
                'email': user_data['email'],
                'firstName': user_data.get('firstName', ''),
                'lastName': user_data.get('lastName', ''),
                'enabled': user_data.get('enabled', True),
                'emailVerified': user_data.get('emailVerified', False),
                'credentials': [{
                    'type': 'password',
                    'value': user_data['password'],
                    'temporary': user_data.get('temporary', False)
                }] if 'password' in user_data else []
            }
            
            response = self.session.post(users_url, headers=headers, json=keycloak_user_data)
            
            if response.status_code == 201:
                # Extract user ID from Location header
                location = response.headers.get('Location', '')
                user_id = location.split('/')[-1] if location else None
                
                logger.info(f"User created successfully: {user_data['username']}")
                return True, user_id, None
            
            elif response.status_code == 409:
                logger.warning(f"User creation failed - User already exists: {user_data['username']}")
                return False, None, "User already exists"
            
            else:
                logger.error(f"User creation failed - Status: {response.status_code}")
                return False, None, f"User creation failed: {response.status_code}"
                
        except Exception as e:
            logger.error(f"Error creating user: {str(e)}")
            return False, None, "Internal user creation error"

    def update_user(self, user_id: str, user_data: Dict[str, Any], admin_token: str) -> Tuple[bool, Optional[str]]:
        """
        Update an existing user in Keycloak
        
        Args:
            user_id (str): User ID to update
            user_data (Dict[str, Any]): User update data
            admin_token (str): Admin access token
            
        Returns:
            Tuple[bool, Optional[str]]: Success status, error message
        """
        try:
            user_url = urljoin(self.admin_base_url, f"users/{user_id}")
            headers = {
                'Authorization': f'Bearer {admin_token}',
                'Content-Type': 'application/json'
            }
            
            response = self.session.put(user_url, headers=headers, json=user_data)
            
            if response.status_code == 204:
                logger.info(f"User updated successfully: {user_id}")
                return True, None
            else:
                logger.error(f"User update failed - Status: {response.status_code}")
                return False, f"User update failed: {response.status_code}"
                
        except Exception as e:
            logger.error(f"Error updating user: {str(e)}")
            return False, "Internal user update error"

    def delete_user(self, user_id: str, admin_token: str) -> Tuple[bool, Optional[str]]:
        """
        Delete a user from Keycloak
        
        Args:
            user_id (str): User ID to delete
            admin_token (str): Admin access token
            
        Returns:
            Tuple[bool, Optional[str]]: Success status, error message
        """
        try:
            user_url = urljoin(self.admin_base_url, f"users/{user_id}")
            headers = {'Authorization': f'Bearer {admin_token}'}
            
            response = self.session.delete(user_url, headers=headers)
            
            if response.status_code == 204:
                logger.info(f"User deleted successfully: {user_id}")
                return True, None
            else:
                logger.error(f"User deletion failed - Status: {response.status_code}")
                return False, f"User deletion failed: {response.status_code}"
                
        except Exception as e:
            logger.error(f"Error deleting user: {str(e)}")
            return False, "Internal user deletion error"

    def get_user_by_username(self, username: str, admin_token: str) -> Tuple[bool, Optional[Dict], Optional[str]]:
        """
        Get user information by username
        
        Args:
            username (str): Username to search for
            admin_token (str): Admin access token
            
        Returns:
            Tuple[bool, Optional[Dict], Optional[str]]: Success status, user data, error message
        """
        try:
            users_url = urljoin(self.admin_base_url, f"users?username={username}&exact=true")
            headers = {'Authorization': f'Bearer {admin_token}'}
            
            response = self.session.get(users_url, headers=headers)
            
            if response.status_code == 200:
                users = response.json()
                if users:
                    user = users[0]  # Take the first (exact) match
                    logger.info(f"User found: {username}")
                    return True, user, None
                else:
                    logger.warning(f"User not found: {username}")
                    return False, None, "User not found"
            else:
                logger.error(f"User search failed - Status: {response.status_code}")
                return False, None, f"User search failed: {response.status_code}"
                
        except Exception as e:
            logger.error(f"Error searching user: {str(e)}")
            return False, None, "Internal user search error"

    def assign_role_to_user(self, user_id: str, role_name: str, admin_token: str) -> Tuple[bool, Optional[str]]:
        """
        Assign a realm role to a user
        
        Args:
            user_id (str): User ID
            role_name (str): Role name to assign
            admin_token (str): Admin access token
            
        Returns:
            Tuple[bool, Optional[str]]: Success status, error message
        """
        try:
            # First, get the role by name
            roles_url = urljoin(self.admin_base_url, f"roles/{role_name}")
            headers = {'Authorization': f'Bearer {admin_token}'}
            
            role_response = self.session.get(roles_url, headers=headers)
            
            if role_response.status_code != 200:
                return False, f"Role '{role_name}' not found"
            
            role = role_response.json()
            
            # Assign the role to the user
            user_roles_url = urljoin(self.admin_base_url, f"users/{user_id}/role-mappings/realm")
            headers['Content-Type'] = 'application/json'
            
            response = self.session.post(user_roles_url, headers=headers, json=[role])
            
            if response.status_code == 204:
                logger.info(f"Role '{role_name}' assigned to user: {user_id}")
                return True, None
            else:
                logger.error(f"Role assignment failed - Status: {response.status_code}")
                return False, f"Role assignment failed: {response.status_code}"
                
        except Exception as e:
            logger.error(f"Error assigning role: {str(e)}")
            return False, "Internal role assignment error"

# Factory function to create auth service instance
def create_auth_service() -> KeycloakAuthService:
    """
    Factory function to create a KeycloakAuthService instance from environment variables
    
    Returns:
        KeycloakAuthService: Configured authentication service instance
    """
    config = KeycloakConfig(
        url=os.getenv('KEYCLOAK_URL', 'http://localhost:8080'),
        realm=os.getenv('KEYCLOAK_REALM', 'angular-app'),
        client_id=os.getenv('KEYCLOAK_CLIENT_ID', 'angular-client'),
        client_secret=os.getenv('KEYCLOAK_CLIENT_SECRET', 'your-client-secret'),
        admin_username=os.getenv('KEYCLOAK_ADMIN_USERNAME'),
        admin_password=os.getenv('KEYCLOAK_ADMIN_PASSWORD')
    )
    
    return KeycloakAuthService(config)

# Example usage and testing functions
if __name__ == "__main__":
    # Example usage
    auth_service = create_auth_service()
    
    # Test authentication
    success, auth_data, error = auth_service.authenticate_user("testuser", "testpassword")
    
    if success:
        print("Authentication successful!")
        print(f"User: {auth_data['user'].username}")
        print(f"Roles: {auth_data['user'].roles}")
        print(f"Access Token: {auth_data['tokens'].access_token[:50]}...")
    else:
        print(f"Authentication failed: {error}")