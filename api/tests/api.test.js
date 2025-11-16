const request = require('supertest');
const app = require('../index');
const db = require('../db');

// Set test environment
process.env.NODE_ENV = 'test';

// Mock database queries
jest.mock('../db', () => ({
  query: jest.fn(),
  getClient: jest.fn(),
  pool: {
    connect: jest.fn(),
    on: jest.fn()
  }
}));

beforeEach(() => {
  // Reset mocks before each test
  jest.clearAllMocks();
  
  // Default mock responses
  db.query.mockResolvedValue({ rows: [] });
});

describe('Network Flow API', () => {
  
  describe('GET /health', () => {
    it('should return health status', async () => {
      const res = await request(app)
        .get('/health')
        .expect(200);
      
      expect(res.body).toHaveProperty('status', 'OK');
      expect(res.body).toHaveProperty('timestamp');
    });
  });

  describe('GET /hosts', () => {
    it('should return hosts list', async () => {
      db.query.mockResolvedValue({ rows: [{ id: 1, ip_address: '192.168.1.1' }] });
      
      const res = await request(app)
        .get('/hosts')
        .expect(200);
      
      expect(Array.isArray(res.body)).toBe(true);
    });
  });

  describe('GET /hosts/:id', () => {
    it('should return 404 for non-existent host', async () => {
      const res = await request(app)
        .get('/hosts/99999')
        .expect(404);
      
      expect(res.body).toHaveProperty('error', 'Host not found');
    });
  });

  describe('GET /flows', () => {
    it('should return flows list', async () => {
      const res = await request(app)
        .get('/flows')
        .expect(200);
      
      expect(Array.isArray(res.body)).toBe(true);
    });

    it('should filter flows by src_ip', async () => {
      const res = await request(app)
        .get('/flows?src_ip=192.168.1.10')
        .expect(200);
      
      expect(Array.isArray(res.body)).toBe(true);
    });

    it('should filter flows by dst_ip', async () => {
      const res = await request(app)
        .get('/flows?dst_ip=10.0.0.5')
        .expect(200);
      
      expect(Array.isArray(res.body)).toBe(true);
    });

    it('should handle pagination', async () => {
      const res = await request(app)
        .get('/flows?limit=10&offset=0')
        .expect(200);
      
      expect(Array.isArray(res.body)).toBe(true);
    });
  });

  describe('GET /services', () => {
    it('should return services list', async () => {
      const res = await request(app)
        .get('/services')
        .expect(200);
      
      expect(Array.isArray(res.body)).toBe(true);
    });

    it('should filter services by host_id', async () => {
      const res = await request(app)
        .get('/services?host_id=1')
        .expect(200);
      
      expect(Array.isArray(res.body)).toBe(true);
    });
  });

  describe('GET /metadata/dictionary', () => {
    it('should return metadata dictionary', async () => {
      const res = await request(app)
        .get('/metadata/dictionary')
        .expect(200);
      
      expect(Array.isArray(res.body)).toBe(true);
    });
  });

  describe('404 handling', () => {
    it('should return 404 for unknown endpoints', async () => {
      const res = await request(app)
        .get('/unknown-endpoint')
        .expect(404);
      
      expect(res.body).toHaveProperty('error', 'Endpoint not found');
    });
  });

});