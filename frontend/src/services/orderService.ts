import axios from 'axios';
import apiClient from './api';
import type { CheckoutPayload, Order } from '../types';

function extractOrderError(err: unknown, fallback: string): Error {
  if (axios.isAxiosError(err)) {
    const data = err.response?.data as Record<string, unknown> | undefined;
    if (data && typeof data.detail === 'string') {
      return new Error(data.detail);
    }
    return new Error(err.message || fallback);
  }
  return err instanceof Error ? err : new Error(fallback);
}

export async function getOrders(): Promise<Order[]> {
  const response = await apiClient.get<{ results: Order[] }>('/orders/');
  return response.data.results;
}

export async function getOrder(orderNumber: string): Promise<Order> {
  const response = await apiClient.get<Order>(`/orders/${orderNumber}/`);
  return response.data;
}

export async function checkout(payload: CheckoutPayload): Promise<Order> {
  try {
    const response = await apiClient.post<Order>('/orders/checkout/', payload);
    return response.data;
  } catch (err) {
    throw extractOrderError(err, 'Checkout failed. Please check your details and try again.');
  }
}

export async function cancelOrder(orderNumber: string): Promise<Order> {
  try {
    const response = await apiClient.post<Order>(`/orders/${orderNumber}/cancel/`, {});
    return response.data;
  } catch (err) {
    throw extractOrderError(err, 'Could not cancel order.');
  }
}
