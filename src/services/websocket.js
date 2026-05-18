/**
 * WebSocket Service
 * Handles real-time streaming connections using Socket.IO
 */

import { io } from 'socket.io-client';

const WS_BASE_URL = process.env.REACT_APP_WS_URL || 'http://localhost:8000';

class WebSocketService {
  constructor() {
    this.socket = null;
    this.listeners = new Map();
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = 5;
    this.reconnectDelay = 3000;
    this.isConnected = false;
  }

  /**
   * Connect to WebSocket server
   */
  connect(endpoint = '/') {
    return new Promise((resolve, reject) => {
      try {
        // Connect to Socket.IO server
        this.socket = io(`${WS_BASE_URL}${endpoint}`, {
          transports: ['websocket', 'polling'],
          reconnection: true,
          reconnectionAttempts: this.maxReconnectAttempts,
          reconnectionDelay: this.reconnectDelay,
        });

        this.socket.on('connect', () => {
          console.log('Socket.IO connected');
          this.isConnected = true;
          this.reconnectAttempts = 0;
          this.emit('connected', true);
          resolve();
        });

        this.socket.on('disconnect', () => {
          console.log('Socket.IO disconnected');
          this.isConnected = false;
          this.emit('connected', false);
        });

        this.socket.on('connect_error', (error) => {
          console.error('Socket.IO connection error:', error);
          this.emit('error', error);
          reject(error);
        });

        this.socket.on('message', (data) => {
          console.log('Received message:', data);
          this.emit('message', data);
        });

        this.socket.on('metrics', (data) => {
          console.log('Received metrics:', data);
          this.emit('metrics', data);
        });

        this.socket.on('anomaly', (data) => {
          console.log('Received anomaly:', data);
          this.emit('anomaly', data);
        });

        this.socket.on('alert', (data) => {
          console.log('Received alert:', data);
          this.emit('alert', data);
        });

        this.socket.on('stream_status', (data) => {
          console.log('Stream status:', data);
          this.emit('stream_status', data);
        });

        // Handle connection timeout
        setTimeout(() => {
          if (!this.isConnected) {
            reject(new Error('Connection timeout'));
          }
        }, 10000);

      } catch (error) {
        console.error('Error creating Socket.IO connection:', error);
        reject(error);
      }
    });
  }

  /**
   * Send message through WebSocket
   */
  send(event, data) {
    if (this.socket && this.socket.connected) {
      this.socket.emit(event, data);
    } else {
      console.warn('Socket.IO is not connected');
    }
  }

  /**
   * Subscribe to event
   */
  on(event, callback) {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, []);
    }
    this.listeners.get(event).push(callback);
  }

  /**
   * Unsubscribe from event
   */
  off(event, callback) {
    if (this.listeners.has(event)) {
      const callbacks = this.listeners.get(event);
      const index = callbacks.indexOf(callback);
      if (index > -1) {
        callbacks.splice(index, 1);
      }
    }
  }

  /**
   * Emit event to all listeners
   */
  emit(event, data) {
    if (this.listeners.has(event)) {
      this.listeners.get(event).forEach((callback) => {
        try {
          callback(data);
        } catch (error) {
          console.error(`Error in ${event} listener:`, error);
        }
      });
    }
  }

  /**
   * Disconnect WebSocket
   */
  disconnect() {
    if (this.socket) {
      this.socket.disconnect();
      this.socket = null;
      this.isConnected = false;
    }
  }

  /**
   * Check if connected
   */
  getConnectionStatus() {
    return this.isConnected;
  }
}

// Export singleton instance
export const wsService = new WebSocketService();
export default wsService;
