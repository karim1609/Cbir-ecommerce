import apiClient from './api';
import type { Cart, CartItem, Product } from '../types';

const CART_KEY = 'cbir_cart';

function loadLocalCart(): Cart {
  try {
    const stored = localStorage.getItem(CART_KEY);
    if (!stored) return { items: [], subtotal: 0, tax: 0, total: 0 };
    return JSON.parse(stored) as Cart;
  } catch {
    return { items: [], subtotal: 0, tax: 0, total: 0 };
  }
}

function saveLocalCart(cart: Cart): void {
  localStorage.setItem(CART_KEY, JSON.stringify(cart));
}

export function calculateTotals(items: CartItem[]): { subtotal: number; tax: number; total: number } {
  const subtotal = Number(items.reduce((sum, item) => sum + item.product.price * item.quantity, 0).toFixed(2));
  const tax = Number((subtotal * 0.1).toFixed(2));
  const total = Number((subtotal + tax).toFixed(2));
  return { subtotal, tax, total };
}

export function getCart(): Cart {
  return loadLocalCart();
}

export function addToCart(product: Product, quantity: number): Cart {
  const cart = loadLocalCart();
  const existing = cart.items.find((i) => i.product.id === product.id);
  if (existing) {
    existing.quantity = Math.min(existing.quantity + quantity, product.stockCount);
  } else {
    cart.items.push({ id: Date.now(), product, quantity: Math.min(quantity, product.stockCount) });
  }
  const totals = calculateTotals(cart.items);
  const updated: Cart = { ...cart, ...totals };
  saveLocalCart(updated);
  return updated;
}

export function removeFromCart(productId: number): Cart {
  const cart = loadLocalCart();
  cart.items = cart.items.filter((i) => i.product.id !== productId);
  const totals = calculateTotals(cart.items);
  const updated: Cart = { ...cart, ...totals };
  saveLocalCart(updated);
  return updated;
}

export function updateQuantity(productId: number, quantity: number): Cart {
  const cart = loadLocalCart();
  const item = cart.items.find((i) => i.product.id === productId);
  if (item) {
    item.quantity = Math.max(1, Math.min(quantity, item.product.stockCount));
  }
  const totals = calculateTotals(cart.items);
  const updated: Cart = { ...cart, ...totals };
  saveLocalCart(updated);
  return updated;
}

export function clearCart(): void {
  localStorage.removeItem(CART_KEY);
}

// Authenticated PostgreSQL Cart API helpers
export async function fetchServerCart(): Promise<Cart> {
  const response = await apiClient.get<Cart>('/cart/');
  return response.data;
}

export async function addServerCartItem(productId: number, quantity: number): Promise<Cart> {
  const response = await apiClient.post<Cart>('/cart/items/', { productId, quantity });
  return response.data;
}

export async function updateServerCartItem(productId: number, quantity: number): Promise<Cart> {
  const response = await apiClient.patch<Cart>(`/cart/items/${productId}/`, { quantity });
  return response.data;
}

export async function removeServerCartItem(productId: number): Promise<Cart> {
  const response = await apiClient.delete<Cart>(`/cart/items/${productId}/`);
  return response.data;
}

export async function clearServerCart(): Promise<Cart> {
  const response = await apiClient.delete<Cart>('/cart/');
  return response.data;
}

export async function mergeGuestCart(): Promise<Cart> {
  const guest = loadLocalCart();
  if (guest.items.length > 0) {
    const payload = {
      items: guest.items.map((item) => ({
        productId: item.product.id,
        quantity: item.quantity,
      })),
    };
    const response = await apiClient.post<Cart>('/cart/merge/', payload);
    clearCart();
    return response.data;
  }
  return fetchServerCart();
}
