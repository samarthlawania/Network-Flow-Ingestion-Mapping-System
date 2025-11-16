# Network Flow Ingestion & Mapping System

A complete network flow ingestion and mapping system with PostgreSQL database, Python ingestion pipeline, and Node.js REST API.

## Features

- **PostgreSQL Database**: Stores hosts, services, flows, and metadata
- **Python Ingestion**: Validates and processes network flow data using Pydantic
- **Node.js REST API**: Express server with endpoints for querying data
- **Docker Support**: PostgreSQL runs in Docker container
- **Testing**: Comprehensive test suites for both Python and Node.js components
- **CI/CD**: GitHub Actions workflow for automated testing
- **Monitoring**: Scripts for database backup and log management

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.11+
- Node.js 18+
- PostgreSQL client tools (for backup script)

### Setup Instructions

1. **Copy environment variables**:
   ```bash
   cp .env.example .env
   ```

2. **Start PostgreSQL database**:
   ```bash
   docker-compose up -d
   ```

3. **Wait for database to be ready** (check with `docker-compose logs postgres`)

4. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

5. **Install Node.js dependencies**:
   ```bash
   cd api
   npm install
   cd ..
   ```

6. **Run ingestion script**:
   ```bash
   python ingest/mock_ingest.py
   ```

7. **Start API server**:
   ```bash
   cd api
   npm start
   ```

8. **Run tests**:
   ```bash
   # Python tests
   python -m pytest tests/ -v
   
   # Node.js tests
   cd api
   npm test
   ```

## API Endpoints

- `GET /health` - Health check
- `GET /hosts` - List all hosts with statistics
- `GET /hosts/:id` - Get specific host with services
- `GET /flows` - List flows (supports filtering by src_ip, dst_ip, time range)
- `GET /services` - List services (supports filtering by host_id)
- `GET /metadata/dictionary` - Get metadata field dictionary

## Scripts

- `scripts/run_ingest.sh` - Run ingestion with logging
- `scripts/db_backup.sh` - Create database backup
- `scripts/check_logs.sh` - View ingestion logs

## Database Schema

- **hosts**: IP addresses and hostnames
- **services**: Services running on hosts
- **flows**: Network flow records
- **ingest_runs**: Ingestion job tracking
- **metadata_dictionary**: Dynamic field tracking

## Testing

The system includes comprehensive tests:
- Python: Pydantic validation and ingestion logic
- Node.js: API endpoint testing with Jest/Supertest
- Postman: End-to-end API testing collection

## Environment Variables

See `.env.example` for all configuration options including database connection settings and API port configuration.