# Web UI Setup

## Features

✅ **User Authentication**
- User registration and login
- Password hashing with bcrypt
- Session management

✅ **MongoDB Storage**
- Users stored in MongoDB
- Sessions stored in MongoDB with TTL (auto-expire after 24 hours)
- User-specific data isolation

✅ **Per-User Sessions**
- Each user has separate sessions
- Session tracking and management
- Automatic session expiration

✅ **Interactive Dashboard**
- Chat interface for asking questions
- Quick action buttons
- Session information display

## Running the Web UI

1. **Make sure MongoDB is connected** (check your `.env` file)

2. **Start the web server:**
   ```bash
   source venv/bin/activate
   python -m web.server
   ```

3. **Access the UI:**
   - Open browser: http://localhost:8000
   - Register a new account or login
   - Start asking questions!

## MongoDB Collections

The system creates these collections:

- **users**: Stores user accounts
  - username (unique)
  - email (unique)
  - password_hash
  - created_at

- **sessions**: Stores active sessions
  - session_id (unique)
  - user_id
  - username
  - created_at
  - last_activity
  - expires_at (TTL index - auto-deletes expired sessions)

## API Endpoints

- `GET /` - Redirects to login or dashboard
- `GET /login` - Login page
- `POST /login` - Handle login
- `GET /register` - Registration page
- `POST /register` - Handle registration
- `GET /dashboard` - Main dashboard (requires auth)
- `POST /api/answer` - Answer questions (requires auth, JSON or form)
- `GET /logout` - Logout and clear session

## User Isolation

Each user's:
- Questions are tracked with their user_id
- Sessions are separate
- Data is isolated in MongoDB queries

## Security Features

- Passwords hashed with bcrypt
- Sessions stored in MongoDB (not in-memory)
- Session expiration (24 hours)
- HTTP-only cookies
- User-specific data access


