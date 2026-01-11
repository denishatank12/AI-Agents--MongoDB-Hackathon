"""Authentication and session management using MongoDB."""
from typing import Optional
from datetime import datetime, timedelta
import bcrypt
from core.mongodb import mongodb_manager
from bson import ObjectId
import secrets


def _truncate_password_bytes(password: str) -> bytes:
    """Truncate password to 72 bytes (bcrypt limit) and return as bytes."""
    password_bytes = password.encode('utf-8')
    if len(password_bytes) > 72:
        return password_bytes[:72]
    return password_bytes


def _hash_password(password: str) -> str:
    """Hash password using bcrypt."""
    password_bytes = _truncate_password_bytes(password)
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode('utf-8')


def _verify_password(password: str, password_hash: str) -> bool:
    """Verify password against hash."""
    password_bytes = _truncate_password_bytes(password)
    hash_bytes = password_hash.encode('utf-8')
    return bcrypt.checkpw(password_bytes, hash_bytes)


class AuthManager:
    """Manages user authentication and sessions using MongoDB."""
    
    async def ensure_indexes(self):
        """Create indexes for users and sessions collections."""
        if mongodb_manager.db is None:
            return  # MongoDB not connected
        
        try:
            # Users collection indexes
            await mongodb_manager.db.users.create_index("username", unique=True)
            await mongodb_manager.db.users.create_index("email", unique=True)
            
            # Sessions collection indexes
            await mongodb_manager.db.sessions.create_index("session_id", unique=True)
            await mongodb_manager.db.sessions.create_index("user_id")
            await mongodb_manager.db.sessions.create_index("expires_at", expireAfterSeconds=0)  # TTL index
        except Exception as e:
            print(f"⚠️  Error creating indexes: {e}")
    
    async def create_user(self, username: str, email: str, password: str) -> bool:
        """Create a new user in MongoDB."""
        if mongodb_manager.db is None:
            raise Exception("MongoDB not connected. Please configure MONGODB_URI in .env file")
        
        # Check if user exists
        existing = await mongodb_manager.db.users.find_one({
            "$or": [{"username": username}, {"email": email}]
        })
        if existing:
            return False
        
        # Hash password (bcrypt limit is 72 bytes - handled automatically)
        hashed = _hash_password(password)
        
        # Create user
        await mongodb_manager.db.users.insert_one({
            "username": username,
            "email": email,
            "password_hash": hashed,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        })
        
        return True
    
    async def verify_user(self, username: str, password: str) -> Optional[dict]:
        """Verify user credentials from MongoDB."""
        if mongodb_manager.db is None:
            raise Exception("MongoDB not connected. Please configure MONGODB_URI in .env file")
        
        user = await mongodb_manager.db.users.find_one({"username": username})
        if not user:
            return None
        
        # Verify password (bcrypt limit is 72 bytes - handled automatically)
        if not _verify_password(password, user["password_hash"]):
            return None
        
        return {
            "user_id": str(user["_id"]),
            "username": user["username"],
            "email": user["email"]
        }
    
    async def create_session(self, user_id: str, username: str) -> str:
        """Create a new session in MongoDB."""
        session_id = secrets.token_urlsafe(32)
        expires_at = datetime.utcnow() + timedelta(hours=24)
        
        await mongodb_manager.db.sessions.insert_one({
            "session_id": session_id,
            "user_id": user_id,
            "username": username,
            "created_at": datetime.utcnow(),
            "last_activity": datetime.utcnow(),
            "expires_at": expires_at
        })
        
        return session_id
    
    async def get_session(self, session_id: str) -> Optional[dict]:
        """Get session data from MongoDB."""
        session = await mongodb_manager.db.sessions.find_one({"session_id": session_id})
        if not session:
            return None
        
        # Check if session expired
        if datetime.utcnow() > session["expires_at"]:
            await self.delete_session(session_id)
            return None
        
        # Update last activity
        await mongodb_manager.db.sessions.update_one(
            {"session_id": session_id},
            {"$set": {"last_activity": datetime.utcnow()}}
        )
        
        return {
            "user_id": session["user_id"],
            "username": session["username"],
            "session_id": session_id
        }
    
    async def delete_session(self, session_id: str):
        """Delete a session from MongoDB."""
        await mongodb_manager.db.sessions.delete_one({"session_id": session_id})
    
    async def get_user_sessions(self, user_id: str) -> list:
        """Get all active sessions for a user from MongoDB."""
        sessions = await mongodb_manager.db.sessions.find(
            {"user_id": user_id, "expires_at": {"$gt": datetime.utcnow()}}
        ).to_list(length=100)
        
        return [s["session_id"] for s in sessions]
    
    async def delete_user_sessions(self, user_id: str):
        """Delete all sessions for a user."""
        await mongodb_manager.db.sessions.delete_many({"user_id": user_id})


# Global auth manager
auth_manager = AuthManager()

