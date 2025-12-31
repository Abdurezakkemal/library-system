# Event-Driven Distributed Library System

## SWENG5111 Mini Project - AASTU

A complete microservices-based library management system implementing event-driven architecture with database-per-service pattern.

## 🏗️ Architecture Overview

### System Components

**Microservices (Database-per-Service Pattern):**
- **User Service** (Port 8001) - PostgreSQL
- **Catalog Service** (Port 8002) - PostgreSQL
- **Borrowing Service** (Port 8003) - PostgreSQL
- **Notification Service** (Worker) - No public port

**Infrastructure:**
- **API Gateway** (Nginx, Port 80) - Routes requests to appropriate services
- **RabbitMQ** (Port 15672) - Message broker for asynchronous events
- **3 PostgreSQL Databases** - One per service

### Communication Patterns

**Synchronous Communication (REST + HTTPX):**
- Borrowing Service → User Service: Verify user exists
- Borrowing Service → Catalog Service: Verify book availability

**Asynchronous Communication (RabbitMQ + Pika):**
- Borrowing Service publishes `book.borrowed` and `book.returned` events
- Catalog Service consumes events to update book availability
- Notification Service consumes all events for logging/simulated notifications

### Event Flow

```
Borrow Book Flow:
1. POST /api/borrow → Borrowing Service
2. Borrowing Service verifies user via User Service
3. Borrowing Service verifies book availability via Catalog Service
4. Borrowing Service creates transaction record
5. Borrowing Service publishes 'book.borrowed' event
6. Catalog Service consumes event → marks book unavailable
7. Notification Service consumes event → logs notification

Return Book Flow:
1. POST /api/return/{id} → Borrowing Service
2. Borrowing Service updates transaction record
3. Borrowing Service publishes 'book.returned' event
4. Catalog Service consumes event → marks book available
5. Notification Service consumes event → logs notification
```

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Git

### Setup & Run

```bash
# Clone and navigate to project
git clone <repository-url>
cd library-system

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Health Checks

```bash
# Check individual services
curl http://localhost:8001/health  # User Service
curl http://localhost:8002/health  # Catalog Service
curl http://localhost:8003/health  # Borrowing Service

# Check gateway
curl http://localhost/health       # Gateway
```

## 📚 API Documentation

### API Gateway Routes

All requests go through the gateway at `http://localhost`:

| Service | Route | Description |
|---------|-------|-------------|
| User | `/api/users/*` | User management |
| Catalog | `/api/books/*` | Book management |
| Borrowing | `/api/borrowings/*` | Borrowing records |
| Borrowing | `/api/borrow` | Borrow a book |
| Borrowing | `/api/return/*` | Return a book |

### User Service API

**Base URL:** `http://localhost/api/users`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/users` | List all users |
| GET | `/users/{id}` | Get user by ID |
| GET | `/users/email/{email}` | Get user by email |
| POST | `/users` | Create new user |
| PUT | `/users/{id}` | Update user |
| DELETE | `/users/{id}` | Delete user |

**Example User Creation:**
```bash
curl -X POST http://localhost/api/users \
  -H "Content-Type: application/json" \
  -d '{
    "name": "John Doe",
    "email": "john@example.com",
    "phone": "+1234567890"
  }'
```

### Catalog Service API

**Base URL:** `http://localhost/api/books`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/books` | List all books |
| GET | `/books/{id}` | Get book by ID |
| GET | `/books/isbn/{isbn}` | Get book by ISBN |
| GET | `/books/available/{id}` | Check book availability |
| POST | `/books` | Create new book |
| PUT | `/books/{id}` | Update book |
| DELETE | `/books/{id}` | Delete book |

**Example Book Creation:**
```bash
curl -X POST http://localhost/api/books \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Clean Code",
    "author": "Robert C. Martin",
    "isbn": "978-0132350884",
    "description": "A handbook of agile software craftsmanship"
  }'
```

### Borrowing Service API

**Base URL:** `http://localhost/api`

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/borrowings` | List all borrowing records |
| GET | `/borrowings/{id}` | Get borrowing by ID |
| GET | `/borrowings/user/{id}` | Get user's borrowings |
| GET | `/borrowings/book/{id}` | Get book's borrowing history |
| GET | `/borrowings/active/user/{id}` | Get user's active borrowings |
| POST | `/borrow` | Borrow a book |
| POST | `/return/{borrowing_id}` | Return a book |

**Example Book Borrowing:**
```bash
curl -X POST http://localhost/api/borrow \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 1,
    "book_id": 1
  }'
```

**Example Book Return:**
```bash
curl -X POST http://localhost/api/return/1
```

## 🔄 Integration Testing

Run the integration test to see the complete flow:

```bash
# Run integration test
python integration_test.py

# Or run inside container
docker-compose exec borrowing-service python /app/integration_test.py
```

The test demonstrates:
1. Creating users and books
2. Borrowing workflow with event propagation
3. Return workflow with event propagation
4. Notification logging

## 🐰 RabbitMQ Management

Access RabbitMQ Management UI at: `http://localhost:15672`
- **Username:** guest
- **Password:** guest

Monitor exchanges, queues, and message flows in real-time.

## 📁 Project Structure

```
library-system/
├── docker-compose.yml          # Master orchestration
├── gateway/
│   ├── Dockerfile             # Nginx container
│   └── nginx.conf            # Reverse proxy config
├── user-service/
│   ├── Dockerfile            # Python container
│   ├── requirements.txt      # Dependencies
│   ├── main.py              # FastAPI app
│   ├── database.py          # SQLAlchemy setup
│   ├── models.py            # User model
│   ├── schemas.py           # Pydantic schemas
│   └── messaging.py         # RabbitMQ utilities
├── catalog-service/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py              # FastAPI + RabbitMQ consumer
│   ├── database.py
│   ├── models.py            # Book model
│   ├── schemas.py
│   └── messaging.py         # Event handling
├── borrowing-service/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py              # Orchestrator service
│   ├── database.py
│   ├── models.py            # Borrowing model
│   ├── schemas.py
│   ├── messaging.py         # Event publishing
│   └── service_client.py    # Inter-service HTTP calls
├── notification-service/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py              # Event consumer worker
│   └── messaging.py         # Notification handling
└── integration_test.py      # End-to-end testing
```

## 🛠️ Development

### Running Individual Services

```bash
# Start only databases and message queue
docker-compose up -d user-db catalog-db borrowing-db rabbitmq

# Start specific service
docker-compose up user-service

# View service logs
docker-compose logs -f user-service
```

### Database Access

```bash
# Access PostgreSQL databases
docker-compose exec user-db psql -U user -d userdb
docker-compose exec catalog-db psql -U catalog -d catalogdb
docker-compose exec borrowing-db psql -U borrowing -d borrowingdb
```

### Environment Variables

Each service uses these environment variables:

**Database Services:**
- `DATABASE_URL`: PostgreSQL connection string

**All Services:**
- `RABBITMQ_HOST`: RabbitMQ hostname (default: rabbitmq)

**Borrowing Service:**
- `USER_SERVICE_URL`: User service URL (default: http://user-service:8001)
- `CATALOG_SERVICE_URL`: Catalog service URL (default: http://catalog-service:8002)

## 📊 Monitoring & Troubleshooting

### Service Health

```bash
# Check all service health
docker-compose ps

# Check specific service logs
docker-compose logs borrowing-service

# Check RabbitMQ queues
docker-compose exec rabbitmq rabbitmqctl list_queues
```

### Common Issues

1. **Services can't connect to databases:**
   - Wait for database health checks to pass
   - Check database logs: `docker-compose logs <service>-db`

2. **RabbitMQ connection failures:**
   - Ensure RabbitMQ is healthy: `docker-compose ps rabbitmq`
   - Check RabbitMQ logs: `docker-compose logs rabbitmq`

3. **Inter-service communication issues:**
   - Verify service names match Docker network names
   - Check service health endpoints

### Log Analysis

```bash
# View all logs
docker-compose logs -f

# View notification service events
docker-compose logs -f notification-service

# Search for specific errors
docker-compose logs | grep ERROR
```

## 🎯 Key Features Implemented

✅ **Microservices Architecture** - Database-per-service pattern
✅ **Event-Driven Communication** - RabbitMQ pub/sub
✅ **Synchronous REST APIs** - HTTPX for inter-service calls
✅ **API Gateway** - Nginx reverse proxy
✅ **Container Orchestration** - Docker Compose
✅ **Health Checks** - All services monitored
✅ **Error Handling** - Comprehensive exception handling
✅ **Data Consistency** - Eventual consistency via events
✅ **Notification System** - Event logging and simulation
✅ **Integration Testing** - End-to-end workflow validation

## 📝 Checklist Compliance

- [x] Database-per-Service pattern implemented
- [x] FastAPI microservices with proper structure
- [x] PostgreSQL databases (one per service)
- [x] RabbitMQ for asynchronous communication
- [x] Synchronous REST calls using HTTPX
- [x] Event publishing with routing keys
- [x] Event consumption for state updates
- [x] Docker containerization
- [x] Master docker-compose.yml
- [x] Nginx API gateway
- [x] Comprehensive README
- [x] Integration testing script
- [x] Clean, PEP8-compliant code
- [x] Proper error handling
- [x] Service discovery via Docker networks

## 🤝 Contributing

1. Follow the existing code structure and patterns
2. Add appropriate error handling and logging
3. Update documentation for API changes
4. Test integrations thoroughly
5. Ensure Docker compatibility

## 📄 License

This project is developed as part of SWENG5111 coursework at AASTU.

