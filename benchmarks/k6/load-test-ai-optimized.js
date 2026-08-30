import http from 'k6/http';
import { check, sleep } from 'k6';

// Identical load profile as baseline for defensible, apples-to-apples benchmarking
export const options = {
  stages: [
    { duration: '10s', target: 20 },   // Warm-up
    { duration: '20s', target: 80 },   // Ramp-up
    { duration: '30s', target: 150 },  // Sustained Peak Load
    { duration: '10s', target: 0 },    // Ramp-down
  ],
  thresholds: {
    http_req_duration: ['p(95)<150'], // Strict AI-driven SLO Latency target
    http_req_failed: ['rate<0.01'],
  },
};

const BASE_URL = __ENV.TARGET_URL || 'http://localhost:8000';

export default function () {
  const params = {
    headers: {
      'Content-Type': 'application/json',
      'X-Benchmark-Mode': 'Turbonomic-AI-Optimized',
    },
  };

  // 1. Transactional Order Generation
  const orderPayload = JSON.stringify({
    item_id: `ITEM-${Math.floor(Math.random() * 500)}`,
    quantity: Math.floor(Math.random() * 5) + 1,
    customer_id: `CUST-${__VU}`,
    compute_intensity: 15,
  });

  const orderRes = http.post(`${BASE_URL}/api/v1/orders`, orderPayload, params);
  check(orderRes, {
    'order status 200': (r) => r.status === 200,
    'order latency within SLO (<150ms)': (r) => r.timings.duration < 150,
  });

  // 2. Analytical Aggregation Query
  if (__ITER % 3 === 0) {
    const analyticsPayload = JSON.stringify({
      metric_type: 'revenue',
      time_window_hours: 24,
      aggregate_functions: ['sum', 'avg', 'p95'],
      sample_size: 2000,
    });
    const analyticsRes = http.post(`${BASE_URL}/api/v1/analytics/query`, analyticsPayload, params);
    check(analyticsRes, {
      'analytics status 200': (r) => r.status === 200,
    });
  }

  sleep(0.2);
}
