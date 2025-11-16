#!/usr/bin/env python3
"""
Tests for network flow ingestion
"""

import pytest
import json
import os
import tempfile
from unittest.mock import patch, MagicMock
import sys

# Add parent directory to path to import ingest module
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ingest.mock_ingest import NetworkFlow, NetworkFlowIngestor

class TestNetworkFlow:
    """Test NetworkFlow Pydantic model validation"""
    
    def test_valid_flow(self):
        """Test valid network flow creation"""
        flow_data = {
            "src_ip": "192.168.1.1",
            "dst_ip": "10.0.0.1",
            "src_port": 443,
            "dst_port": 80,
            "protocol": "TCP",
            "bytes_sent": 1024,
            "bytes_received": 2048,
            "packets_sent": 10,
            "packets_received": 15,
            "start_time": "2024-01-15T10:30:00Z"
        }
        
        flow = NetworkFlow(**flow_data)
        assert flow.src_ip == "192.168.1.1"
        assert flow.protocol == "TCP"
        assert flow.bytes_sent == 1024
    
    def test_invalid_protocol(self):
        """Test invalid protocol validation"""
        flow_data = {
            "src_ip": "192.168.1.1",
            "dst_ip": "10.0.0.1",
            "src_port": 443,
            "dst_port": 80,
            "protocol": "INVALID",
            "bytes_sent": 1024,
            "bytes_received": 2048,
            "packets_sent": 10,
            "packets_received": 15,
            "start_time": "2024-01-15T10:30:00Z"
        }
        
        with pytest.raises(ValueError):
            NetworkFlow(**flow_data)
    
    def test_invalid_port(self):
        """Test invalid port validation"""
        flow_data = {
            "src_ip": "192.168.1.1",
            "dst_ip": "10.0.0.1",
            "src_port": 70000,  # Invalid port
            "dst_port": 80,
            "protocol": "TCP",
            "bytes_sent": 1024,
            "bytes_received": 2048,
            "packets_sent": 10,
            "packets_received": 15,
            "start_time": "2024-01-15T10:30:00Z"
        }
        
        with pytest.raises(ValueError):
            NetworkFlow(**flow_data)

class TestNetworkFlowIngestor:
    """Test NetworkFlowIngestor functionality"""
    
    @pytest.fixture
    def mock_ingestor(self):
        """Create ingestor with mocked database connection"""
        with patch.dict(os.environ, {
            'DB_HOST': 'localhost',
            'DB_NAME': 'networkflow_test',
            'DB_USER': 'postgres',
            'DB_PASSWORD': 'kesebtaye'
        }):
            ingestor = NetworkFlowIngestor()
            ingestor.conn = MagicMock()
            return ingestor
    
    def test_upsert_host(self, mock_ingestor):
        """Test host upsert functionality"""
        # Mock cursor
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = [1]
        mock_ingestor.conn.cursor.return_value.__enter__.return_value = mock_cursor
        
        host_id = mock_ingestor.upsert_host("192.168.1.1", "test-host")
        
        assert host_id == 1
        mock_cursor.execute.assert_called_once()
    
    def test_process_flow_record(self, mock_ingestor):
        """Test flow record processing"""
        # Mock cursor
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = [1]
        mock_ingestor.conn.cursor.return_value.__enter__.return_value = mock_cursor
        
        record = {
            "src_ip": "192.168.1.1",
            "dst_ip": "10.0.0.1",
            "src_port": 443,
            "dst_port": 80,
            "protocol": "TCP",
            "bytes_sent": 1024,
            "bytes_received": 2048,
            "packets_sent": 10,
            "packets_received": 15,
            "start_time": "2024-01-15T10:30:00Z",
            "service_name": "HTTPS"
        }
        
        mock_ingestor.process_flow_record(record)
        
        assert mock_ingestor.stats['processed'] == 1
        assert mock_ingestor.stats['inserted'] == 1
        assert mock_ingestor.stats['errors'] == 0
    
    def test_process_invalid_record(self, mock_ingestor):
        """Test processing invalid record"""
        record = {
            "src_ip": "192.168.1.1",
            "dst_ip": "10.0.0.1",
            "src_port": 70000,  # Invalid port
            "dst_port": 80,
            "protocol": "TCP",
            "bytes_sent": 1024,
            "bytes_received": 2048,
            "packets_sent": 10,
            "packets_received": 15,
            "start_time": "2024-01-15T10:30:00Z"
        }
        
        mock_ingestor.process_flow_record(record)
        
        assert mock_ingestor.stats['errors'] == 1
    
    @patch('ingest.mock_ingest.NetworkFlowIngestor.connect_db')
    @patch('builtins.open')
    @patch('json.load')
    def test_run_ingestion(self, mock_json_load, mock_open, mock_connect_db, mock_ingestor):
        """Test full ingestion run"""
        # Mock sample data
        sample_data = [{
            "src_ip": "192.168.1.1",
            "dst_ip": "10.0.0.1",
            "src_port": 443,
            "dst_port": 80,
            "protocol": "TCP",
            "bytes_sent": 1024,
            "bytes_received": 2048,
            "packets_sent": 10,
            "packets_received": 15,
            "start_time": "2024-01-15T10:30:00Z"
        }]
        
        mock_json_load.return_value = sample_data
        
        # Mock cursor
        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = [1]
        mock_ingestor.conn.cursor.return_value.__enter__.return_value = mock_cursor
        
        mock_ingestor.run_ingestion()
        
        assert mock_ingestor.stats['processed'] == 1

if __name__ == "__main__":
    pytest.main([__file__])