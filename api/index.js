const express = require('express');
const cors = require('cors');
const db = require('./db');
require('dotenv').config();

const app = express();
const PORT = process.env.API_PORT || 3000;

// Middleware
app.use(cors());
app.use(express.json());

// Health check endpoint
app.get('/health', (req, res) => {
  res.json({ status: 'OK', timestamp: new Date().toISOString() });
});

// GET /hosts - List all hosts
app.get('/hosts', async (req, res) => {
  try {
    const result = await db.query(`
      SELECT h.*, 
             COUNT(s.id) as service_count,
             COUNT(DISTINCT f1.id) + COUNT(DISTINCT f2.id) as flow_count
      FROM hosts h
      LEFT JOIN services s ON h.id = s.host_id
      LEFT JOIN flows f1 ON h.ip_address = f1.src_ip
      LEFT JOIN flows f2 ON h.ip_address = f2.dst_ip
      GROUP BY h.id
      ORDER BY h.created_at DESC
    `);
    res.json(result.rows);
  } catch (err) {
    console.error('Error fetching hosts:', err);
    res.status(500).json({ error: 'Internal server error' });
  }
});

// GET /hosts/:id - Get specific host
app.get('/hosts/:id', async (req, res) => {
  try {
    const { id } = req.params;
    const result = await db.query(`
      SELECT h.*,
             json_agg(DISTINCT s.*) FILTER (WHERE s.id IS NOT NULL) as services
      FROM hosts h
      LEFT JOIN services s ON h.id = s.host_id
      WHERE h.id = $1
      GROUP BY h.id
    `, [id]);
    
    if (result.rows.length === 0) {
      return res.status(404).json({ error: 'Host not found' });
    }
    
    res.json(result.rows[0]);
  } catch (err) {
    console.error('Error fetching host:', err);
    res.status(500).json({ error: 'Internal server error' });
  }
});

// GET /flows - List flows with optional filters
app.get('/flows', async (req, res) => {
  try {
    const { src_ip, dst_ip, start_time, end_time, limit = 100, offset = 0 } = req.query;
    
    let query = 'SELECT * FROM flows WHERE 1=1';
    const params = [];
    let paramCount = 0;
    
    if (src_ip) {
      paramCount++;
      query += ` AND src_ip = $${paramCount}`;
      params.push(src_ip);
    }
    
    if (dst_ip) {
      paramCount++;
      query += ` AND dst_ip = $${paramCount}`;
      params.push(dst_ip);
    }
    
    if (start_time) {
      paramCount++;
      query += ` AND start_time >= $${paramCount}`;
      params.push(start_time);
    }
    
    if (end_time) {
      paramCount++;
      query += ` AND start_time <= $${paramCount}`;
      params.push(end_time);
    }
    
    query += ` ORDER BY start_time DESC LIMIT $${paramCount + 1} OFFSET $${paramCount + 2}`;
    params.push(parseInt(limit), parseInt(offset));
    
    const result = await db.query(query, params);
    res.json(result.rows);
  } catch (err) {
    console.error('Error fetching flows:', err);
    res.status(500).json({ error: 'Internal server error' });
  }
});

// GET /services - List services with optional host filter
app.get('/services', async (req, res) => {
  try {
    const { host_id } = req.query;
    
    let query = `
      SELECT s.*, h.ip_address, h.hostname
      FROM services s
      JOIN hosts h ON s.host_id = h.id
    `;
    const params = [];
    
    if (host_id) {
      query += ' WHERE s.host_id = $1';
      params.push(host_id);
    }
    
    query += ' ORDER BY s.created_at DESC';
    
    const result = await db.query(query, params);
    res.json(result.rows);
  } catch (err) {
    console.error('Error fetching services:', err);
    res.status(500).json({ error: 'Internal server error' });
  }
});

// GET /metadata/dictionary - Get metadata dictionary
app.get('/metadata/dictionary', async (req, res) => {
  try {
    const result = await db.query(`
      SELECT * FROM metadata_dictionary
      ORDER BY occurrence_count DESC, field_name ASC
    `);
    res.json(result.rows);
  } catch (err) {
    console.error('Error fetching metadata dictionary:', err);
    res.status(500).json({ error: 'Internal server error' });
  }
});

// Error handling middleware
app.use((err, req, res, next) => {
  console.error(err.stack);
  res.status(500).json({ error: 'Something went wrong!' });
});

// 404 handler
app.use((req, res) => {
  res.status(404).json({ error: 'Endpoint not found' });
});

// Start server
if (require.main === module) {
  app.listen(PORT, () => {
    console.log(`Network Flow API server running on port ${PORT}`);
  });
}

module.exports = app;