// mobile-app/src/services/api.ts
import axios from 'axios';

// Backend API base URL
// For development: Use your local IP address or localhost
// For production: Use your deployed backend URL
const API_BASE_URL = __DEV__
  ? 'http://192.168.1.8:8000'  // Your PC's IP address for real device testing
  : 'https://your-production-backend.com';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000, // 30 seconds timeout
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor for logging
api.interceptors.request.use(
  (config) => {
    console.log(`📡 API Request: ${config.method?.toUpperCase()} ${config.url}`);
    return config;
  },
  (error) => {
    console.error('❌ API Request Error:', error);
    return Promise.reject(error);
  }
);

// Response interceptor for logging
api.interceptors.response.use(
  (response) => {
    console.log(`✅ API Response: ${response.config.url} - Status ${response.status}`);
    return response;
  },
  (error) => {
    console.error('❌ API Response Error:', error.response?.status, error.message);
    return Promise.reject(error);
  }
);

// ============================================
// API Functions
// ============================================

/**
 * Health check endpoint
 */
export const healthCheck = async () => {
  try {
    const response = await api.get('/');
    return response.data;
  } catch (error: any) {
    throw new Error(error.response?.data?.detail || error.message || 'Health check failed');
  }
};

/**
 * Extract style code from size tag image
 */
export const extractStyleCode = async (image: string) => {
  try {
    const response = await api.post('/api/v2/extract-style-code', {
      image,
    });
    return response.data;
  } catch (error: any) {
    throw new Error(error.response?.data?.detail || error.message || 'Style code extraction failed');
  }
};

/**
 * Identify sneaker from profile image
 */
export const identifySneaker = async (image: string) => {
  try {
    const response = await api.post('/api/v2/identify-sneaker', {
      image,
    });
    return response.data;
  } catch (error: any) {
    throw new Error(error.response?.data?.detail || error.message || 'Sneaker identification failed');
  }
};

/**
 * Complete sneaker scan with all Phase 1 features
 */
export const scanSneaker = async (
  profileImage: string,
  tagImage: string,
  userCity: string
) => {
  try {
    const response = await api.post('/api/v2/scan-sneaker', {
      profile_image: profileImage,
      tag_image: tagImage,
      user_city: userCity,
    });
    return response.data;
  } catch (error: any) {
    throw new Error(error.response?.data?.detail || error.message || 'Scan failed');
  }
};

export default api;
