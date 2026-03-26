# Scalable REST API Backend

A production-ready FastAPI backend with JWT authentication, role-based access control (RBAC), and MongoDB integration.

## Features

✅ **Authentication & Authorization**
- User registration with email verification
- JWT-based login with bearer tokens
- Role-based access control (user/admin)
- Password hashing with bcrypt

✅ **Task Management API**
- Create, read, update, delete tasks
- Owner-based access (users see only their tasks, admins see all)
- Task status tracking (pending, in_progress, completed)

✅ **Database**
- MongoDB with async motor driver for high performance
- Indexed collections for fast queries

✅ **API Design**
- RESTful endpoints with semantic HTTP status codes
- Request validation with Pydantic
- Standardized error responses
- Automatic API documentation at `/docs` (Swagger UI)

✅ **Security**
- CORS enabled for frontend integration
- Input sanitization and validation
- Environment-based configuration

---

## Environment Variables

Create a `.env` file in the `server/` directory with these required variables:

```
MONGODB_URL=mongodb+srv://username:password@cluster.mongodb.net/dbname
SECRET_KEY=your-secure-random-key
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

### How to get each variable:

**MONGODB_URL:**
- **MongoDB Atlas (recommended for production):**
  1. Go to [MongoDB Atlas](https://www.mongodb.com/cloud/atlas)
  2. Create a cluster
  3. Get connection string: `mongodb+srv://user:password@cluster.mongodb.net/assignment_db`
  
- **Local MongoDB:**
  ```
  mongodb://localhost:27017
  ```

**SECRET_KEY:**
Generate a secure random key:
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

---

## Installation & Setup

### 1. Install Dependencies

```bash
cd server
pip install -r requirements.txt
```

### 2. Set Environment Variables

```bash
# Copy the example
cp .env.example .env

# Edit .env with your actual values
nano .env
```

### 3. Run the API Server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`
- **Swagger Docs:** `http://localhost:8000/docs`
- **ReDoc:** `http://localhost:8000/redoc`

---

## API Endpoints

### Authentication

#### Register User
```bash
POST /api/v1/auth/register
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "securepassword123"
}
```

**Response (201):**
```json
{
  "id": "507f1f77bcf86cd799439011",
  "email": "user@example.com",
  "role": "user",
  "is_active": true,
  "created_at": "2024-03-26T10:30:00"
}
```

**Note:** First registered user is automatically assigned `admin` role.

#### Login User
```bash
POST /api/v1/auth/login
Content-Type: application/x-www-form-urlencoded

username=user@example.com&password=securepassword123
```

**Response (200):**
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

---

### Users (Authenticated)

#### Get Current User Profile
```bash
GET /api/v1/users/me
Authorization: Bearer <access_token>
```

#### List All Users (Admin Only)
```bash
GET /api/v1/users?skip=0&limit=20
Authorization: Bearer <access_token>
```

---

### Tasks (Authenticated)

#### Create Task
```bash
POST /api/v1/tasks
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "title": "Implement login feature",
  "description": "Add JWT authentication to the API"
}
```

**Response (201):**
```json
{
  "id": "507f1f77bcf86cd799439012",
  "title": "Implement login feature",
  "description": "Add JWT authentication to the API",
  "status": "pending",
  "owner_id": "507f1f77bcf86cd799439011",
  "created_at": "2024-03-26T10:30:00",
  "updated_at": "2024-03-26T10:30:00"
}
```

#### List Tasks
```bash
GET /api/v1/tasks?skip=0&limit=20
Authorization: Bearer <access_token>
```

**Response (200):**
```json
{
  "total": 5,
  "items": [
    {
      "id": "507f1f77bcf86cd799439012",
      "title": "Implement login feature",
      "description": "Add JWT authentication",
      "status": "pending",
      "owner_id": "507f1f77bcf86cd799439011",
      "created_at": "2024-03-26T10:30:00",
      "updated_at": "2024-03-26T10:30:00"
    }
  ]
}
```

#### Get Single Task
```bash
GET /api/v1/tasks/507f1f77bcf86cd799439012
Authorization: Bearer <access_token>
```

#### Update Task
```bash
PUT /api/v1/tasks/507f1f77bcf86cd799439012
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "title": "Updated title",
  "status": "in_progress"
}
```

#### Delete Task
```bash
DELETE /api/v1/tasks/507f1f77bcf86cd799439012
Authorization: Bearer <access_token>
```

**Response (204):** No content

---

## Testing with cURL

```bash
# Register
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"testpass123"}'

# Login
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d 'username=test@example.com&password=testpass123'

# Get token and use it
TOKEN="your_access_token_here"
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/users/me

# Create task
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"My first task","description":"Do something"}'
```

---

## Project Structure

```
server/
├── requirements.txt          # Python dependencies
├── .env.example              # Environment variables template
├── app/
│   ├── main.py              # FastAPI app setup
│   ├── database.py          # MongoDB connection
│   ├── models.py            # Pydantic models
│   ├── schemas.py           # Request/response schemas
│   ├── dependencies.py      # Auth dependencies
│   ├── utils/
│   │   └── security.py      # JWT & password utilities
│   └── routes/
│       ├── user.py          # Auth & user endpoints
│       └── task.py          # Task CRUD endpoints
```

---

## Error Handling

All errors return a consistent JSON structure:

```json
{
  "success": false,
  "error": {
    "message": "Invalid authentication credentials",
    "status_code": 401
  }
}
```

### Common Status Codes
- `200` - Success
- `201` - Created
- `204` - No content (successful delete)
- `400` - Bad request (validation error)
- `401` - Unauthorized (missing/invalid token)
- `403` - Forbidden (insufficient permissions)
- `404` - Not found
- `422` - Validation error (detailed)

---

## Scalability Considerations

### Current Architecture
- **Async FastAPI:** Non-blocking I/O for handling multiple concurrent requests
- **MongoDB:** Horizontal scalability through sharding
- **Stateless API:** Can be deployed behind a load balancer

### For Production
1. **Caching:** Add Redis for token blacklist and frequently accessed data
2. **Rate Limiting:** Implement rate limiting to prevent abuse
3. **Logging:** Add structured logging with request/response tracking
4. **Monitoring:** Use Prometheus/Grafana for metrics
5. **Docker:** Containerize with Docker for consistent deployments
6. **CI/CD:** Set up GitHub Actions for automated testing and deployment
7. **Database Replication:** Enable MongoDB replica sets for high availability

### Deployment Options
- **Heroku/Railway:** Simple deployment with environment variables
- **AWS (EC2 + RDS):** Full control with auto-scaling
- **Google Cloud Run:** Serverless option for variable loads
- **DigitalOcean App Platform:** Cost-effective option

---

## Testing

To test the API, use the Swagger UI at `http://localhost:8000/docs`

Or use Postman/Insomnia with the endpoints listed above.

---

## Notes

- The first registered user is automatically promoted to admin
- Users can only see/modify their own tasks
- Admins can see all users and all tasks  
- Passwords are hashed with bcrypt (never stored in plain text)
- JWT tokens expire after the configured `ACCESS_TOKEN_EXPIRE_MINUTES`
