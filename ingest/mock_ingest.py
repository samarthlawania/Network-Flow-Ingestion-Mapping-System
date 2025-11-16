#!/usr/bin/env python3
"""
Network Flow Ingestion Script
Loads sample data, validates, and upserts to PostgreSQL
"""

import json
import os
import sys
from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, field_validator, Field
import psycopg2
from psycopg2.extras import RealDictCursor
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class NetworkFlow(BaseModel):
    """Pydantic model for network flow validation"""
    src_ip: str
    dst_ip: str
    src_port: int = Field(ge=1, le=65535)
    dst_port: int = Field(ge=1, le=65535)
    protocol: str
    bytes_sent: int = Field(ge=0)
    bytes_received: int = Field(ge=0)
    packets_sent: int = Field(ge=0)
    packets_received: int = Field(ge=0)
    start_time: str
    end_time: Optional[str] = None
    src_hostname: Optional[str] = None
    dst_hostname: Optional[str] = None
    service_name: Optional[str] = None
    
    @field_validator('protocol')
    @classmethod
    def validate_protocol(cls, v):
        if v.upper() not in ['TCP', 'UDP', 'ICMP']:
            raise ValueError('Protocol must be TCP, UDP, or ICMP')
        return v.upper()

class NetworkFlowIngestor:
    def __init__(self):
        self.db_config = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': os.getenv('DB_PORT', '5432'),
            'database': os.getenv('DB_NAME', 'networkflow'),
            'user': os.getenv('DB_USER', 'postgres'),
            'password': os.getenv('DB_PASSWORD', 'kesebtaye')
        }
        self.conn = None
        self.stats = {
            'processed': 0,
            'inserted': 0,
            'updated': 0,
            'errors': 0
        }

    def connect_db(self):
        """Connect to PostgreSQL database"""
        try:
            self.conn = psycopg2.connect(**self.db_config)
            self.conn.autocommit = False
            logger.info("Connected to database successfully")
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
            sys.exit(1)

    def upsert_host(self, ip_address: str, hostname: Optional[str] = None, metadata: Dict = None) -> int:
        """Upsert host record and return host_id"""
        if metadata is None:
            metadata = {}
        
        with self.conn.cursor() as cur:
            cur.execute("""
                INSERT INTO hosts (ip_address, hostname, metadata, updated_at)
                VALUES (%s, %s, %s, CURRENT_TIMESTAMP)
                ON CONFLICT (ip_address) 
                DO UPDATE SET 
                    hostname = COALESCE(EXCLUDED.hostname, hosts.hostname),
                    metadata = hosts.metadata || EXCLUDED.metadata,
                    updated_at = CURRENT_TIMESTAMP
                RETURNING id
            """, (ip_address, hostname, json.dumps(metadata)))
            return cur.fetchone()[0]

    def upsert_service(self, host_id: int, port: int, protocol: str, service_name: Optional[str] = None, metadata: Dict = None) -> int:
        """Upsert service record and return service_id"""
        if metadata is None:
            metadata = {}
            
        with self.conn.cursor() as cur:
            cur.execute("""
                INSERT INTO services (host_id, port, protocol, service_name, metadata, updated_at)
                VALUES (%s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
                ON CONFLICT (host_id, port, protocol)
                DO UPDATE SET
                    service_name = COALESCE(EXCLUDED.service_name, services.service_name),
                    metadata = services.metadata || EXCLUDED.metadata,
                    updated_at = CURRENT_TIMESTAMP
                RETURNING id
            """, (host_id, port, protocol, service_name, json.dumps(metadata)))
            return cur.fetchone()[0]

    def insert_flow(self, flow_data: NetworkFlow, metadata: Dict = None):
        """Insert flow record"""
        if metadata is None:
            metadata = {}
            
        with self.conn.cursor() as cur:
            cur.execute("""
                INSERT INTO flows (
                    src_ip, dst_ip, src_port, dst_port, protocol,
                    bytes_sent, bytes_received, packets_sent, packets_received,
                    start_time, end_time, metadata
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                flow_data.src_ip, flow_data.dst_ip, flow_data.src_port, flow_data.dst_port,
                flow_data.protocol, flow_data.bytes_sent, flow_data.bytes_received,
                flow_data.packets_sent, flow_data.packets_received,
                flow_data.start_time, flow_data.end_time, json.dumps(metadata)
            ))

    def update_metadata_dictionary(self, field_name: str, field_type: str = 'string'):
        """Update metadata dictionary with new fields"""
        with self.conn.cursor() as cur:
            cur.execute("""
                INSERT INTO metadata_dictionary (field_name, field_type, last_seen, occurrence_count)
                VALUES (%s, %s, CURRENT_TIMESTAMP, 1)
                ON CONFLICT (field_name)
                DO UPDATE SET
                    last_seen = CURRENT_TIMESTAMP,
                    occurrence_count = metadata_dictionary.occurrence_count + 1
            """, (field_name, field_type))

    def process_flow_record(self, record: Dict[str, Any]):
        """Process a single flow record"""
        try:
            # Validate record
            flow = NetworkFlow(**record)
            self.stats['processed'] += 1
            
            # Extract metadata (fields not in the main flow model)
            metadata = {k: v for k, v in record.items() 
                       if k not in NetworkFlow.model_fields}
            
            # Update metadata dictionary for new fields
            for field_name in metadata.keys():
                self.update_metadata_dictionary(field_name)
            
            # Upsert source host
            src_host_id = self.upsert_host(
                flow.src_ip, 
                flow.src_hostname,
                {'type': 'source'} if flow.src_hostname else {}
            )
            
            # Upsert destination host
            dst_host_id = self.upsert_host(
                flow.dst_ip,
                flow.dst_hostname,
                {'type': 'destination'} if flow.dst_hostname else {}
            )
            
            # Upsert services
            if flow.service_name:
                self.upsert_service(src_host_id, flow.src_port, flow.protocol, flow.service_name)
                self.upsert_service(dst_host_id, flow.dst_port, flow.protocol, flow.service_name)
            
            # Insert flow
            self.insert_flow(flow, metadata)
            self.stats['inserted'] += 1
            
        except Exception as e:
            logger.error(f"Error processing record: {e}")
            self.stats['errors'] += 1

    def create_ingest_run(self) -> int:
        """Create ingest run record and return run_id"""
        with self.conn.cursor() as cur:
            cur.execute("""
                INSERT INTO ingest_runs (run_timestamp, status)
                VALUES (CURRENT_TIMESTAMP, 'running')
                RETURNING id
            """)
            return cur.fetchone()[0]

    def update_ingest_run(self, run_id: int):
        """Update ingest run with final statistics"""
        with self.conn.cursor() as cur:
            cur.execute("""
                UPDATE ingest_runs SET
                    records_processed = %s,
                    records_inserted = %s,
                    records_updated = %s,
                    errors = %s,
                    status = 'completed'
                WHERE id = %s
            """, (
                self.stats['processed'],
                self.stats['inserted'],
                self.stats['updated'],
                self.stats['errors'],
                run_id
            ))

    def run_ingestion(self):
        """Main ingestion process"""
        logger.info("Starting network flow ingestion")
        
        # Connect to database
        self.connect_db()
        
        try:
            # Create ingest run
            run_id = self.create_ingest_run()
            
            # Load sample data
            sample_file = os.path.join(os.path.dirname(__file__), 'sample_api_response.json')
            with open(sample_file, 'r') as f:
                records = json.load(f)
            
            logger.info(f"Loaded {len(records)} records from sample file")
            
            # Process each record
            for record in records:
                self.process_flow_record(record)
            
            # Commit transaction
            self.conn.commit()
            
            # Update ingest run
            self.update_ingest_run(run_id)
            self.conn.commit()
            
            # Print summary
            logger.info("Ingestion completed successfully")
            logger.info(f"Summary: Processed={self.stats['processed']}, "
                       f"Inserted={self.stats['inserted']}, "
                       f"Updated={self.stats['updated']}, "
                       f"Errors={self.stats['errors']}")
            
        except Exception as e:
            logger.error(f"Ingestion failed: {e}")
            if self.conn:
                self.conn.rollback()
            sys.exit(1)
        finally:
            if self.conn:
                self.conn.close()

if __name__ == "__main__":
    ingestor = NetworkFlowIngestor()
    ingestor.run_ingestion()