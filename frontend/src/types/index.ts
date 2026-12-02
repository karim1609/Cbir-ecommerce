// ============================================================
// Core Types for CBIR E-Commerce Platform
// ============================================================

export interface Category {
  id: number;
  name: string;
  slug: string;
  description: string;
  image: string;
  productCount: number;
}

export interface ProductImage {
  id: number;
  url: string;
  alt: string;
  isPrimary: boolean;
}

export interface Product {
  id: number;
  name: string;
  slug: string;
  description: string;
  price: number;
  originalPrice?: number;
  category: Category;
  images: ProductImage[];
  rating: number;
  reviewCount: number;
  inStock: boolean;
  stockCount: number;
  tags: string[];
  brand: string;
  isFeatured: boolean;
  isTrending: boolean;
  createdAt: string;
}

export interface CartItem {
  id: number;
  product: Product;
  quantity: number;
}

export interface Cart {
  items: CartItem[];
  subtotal: number;
  tax: number;
  total: number;
}

export interface OrderItem {
  id: number;
  product: Product;
  quantity: number;
  price: number;
}

export interface Order {
  id: number;
  orderNumber: string;
  status: 'pending' | 'processing' | 'shipped' | 'delivered' | 'cancelled';
  items: OrderItem[];
  subtotal: number;
  tax: number;
  shipping: number;
  total: number;
  shippingAddress: Address;
  payment?: Payment | null;
  createdAt: string;
  updatedAt: string;
}

export interface Address {
  fullName: string;
  phone?: string;
  street: string;
  city: string;
  state: string;
  postalCode: string;
  country: string;
}

export interface UserSession {
  id: string;
  ipAddress: string | null;
  userAgent: string;
  isActive: boolean;
  isCurrent: boolean;
  createdAt: string;
  lastActivityAt: string;
  expiresAt: string;
}

export interface Payment {
  id: string;
  paymentMethod: 'card' | 'cash_on_delivery' | 'stripe';
  provider: string;
  transactionId: string;
  amount: number;
  currency: string;
  status: 'pending' | 'succeeded' | 'failed' | 'refunded';
  cardBrand: string;
  cardLast4: string;
  failureReason: string;
  paidAt: string | null;
  createdAt: string;
}

export interface CheckoutPayload {
  shippingAddress: Address & { phone: string };
  paymentMethod: 'card' | 'cash_on_delivery';
  cardBrand?: string;
  cardLast4?: string;
  simulateOutcome?: 'succeed' | 'fail';
  items?: { productId: number; quantity: number }[];
}

export interface User {
  id: number;
  firstName: string;
  lastName: string;
  email: string;
  phone?: string;
  avatar?: string;
  address?: Address;
  createdAt: string;
}

export interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
}

// CBIR Search
export interface SearchResult {
  product: Product;
  similarityScore: number;
  rank: number;
}

export interface SearchResponse {
  queryImage: string;
  results: SearchResult[];
  totalFound: number;
  searchTime: number;
}

// API Response shapes
export interface PaginatedResponse<T> {
  results: T[];
  count: number;
  next: string | null;
  previous: string | null;
  totalPages: number;
  currentPage: number;
}

export interface ApiError {
  message: string;
  code?: string;
  details?: Record<string, string[]>;
}

// Filter / Sort
export interface ProductFilters {
  category?: string;
  minPrice?: number;
  maxPrice?: number;
  rating?: number;
  inStock?: boolean;
  search?: string;
  sortBy?: 'name' | 'price_asc' | 'price_desc' | 'rating' | 'newest';
  page?: number;
  pageSize?: number;
}

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface RegisterData {
  firstName: string;
  lastName: string;
  email: string;
  password: string;
  confirmPassword: string;
}

