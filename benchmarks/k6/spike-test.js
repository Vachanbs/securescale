import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  stages: [
    { duration: '5s', target: 10 },    // Low baseline
    { duration: '10s', target: 300 },  // Extreme spike
    { duration: '15s', target: 300 },  // High stress
    { duration: '5s', target: 0 },     // Immediate recovery
  ],
  thresholds: {
    http_req_failed: ['rate<0.05'],
  },
};

const BASE_URL = __ENV.TARGET_URL || 'http://localhost:8000';

export default function () {
  const payload = JSON.stringify({
    item_id: `SPIKE-ITEM-${__VU}`,
    quantity: 1,
    customer_id: `SPIKE-CUST-${__VU}`,
    compute_intensity: 20,
  });

  const res = http.post(`${BASE_URL}/api/v1/orders`, payload, {
    headers: { 'Content-Type': 'application/json' },
  });

  check(res, {
    'status is 200': (r) => r.status === 200,
  });

  sleep(0.05);
}
