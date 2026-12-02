import { createContext, useContext, useEffect, useState, useCallback, useRef } from 'react';
import type { ReactNode } from 'react';
import type { Cart, Product } from '../types';
import * as cartService from '../services/cartService';
import { useAuth } from './AuthContext';

interface CartContextValue {
  cart: Cart;
  itemCount: number;
  addItem: (product: Product, quantity?: number) => void;
  removeItem: (productId: number) => void;
  updateQuantity: (productId: number, quantity: number) => void;
  clearCart: () => void;
  refreshCart: () => Promise<void>;
}

const EMPTY_CART: Cart = { items: [], subtotal: 0, tax: 0, total: 0 };

const CartContext = createContext<CartContextValue | null>(null);

export function CartProvider({ children }: { children: ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth();
  const [cart, setCart] = useState<Cart>(() => cartService.getCart());
  const wasAuthenticatedRef = useRef(false);

  const refreshCart = useCallback(async () => {
    if (!isAuthenticated) {
      setCart(cartService.getCart());
      return;
    }
    try {
      const serverCart = await cartService.fetchServerCart();
      setCart(serverCart);
    } catch (err) {
      console.error('Failed to load server cart:', err);
    }
  }, [isAuthenticated]);

  useEffect(() => {
    if (isLoading) return;

    if (isAuthenticated) {
      wasAuthenticatedRef.current = true;
      cartService
        .mergeGuestCart()
        .then(setCart)
        .catch((err) => console.error('Failed to sync cart:', err));
    } else if (wasAuthenticatedRef.current) {
      wasAuthenticatedRef.current = false;
      cartService.clearCart();
      setCart(EMPTY_CART);
    } else {
      setCart(cartService.getCart());
    }
  }, [isAuthenticated, isLoading]);

  const addItem = useCallback(
    (product: Product, quantity = 1) => {
      if (isAuthenticated) {
        cartService
          .addServerCartItem(product.id, quantity)
          .then(setCart)
          .catch((err) => console.error('Add to cart failed:', err));
      } else {
        setCart(cartService.addToCart(product, quantity));
      }
    },
    [isAuthenticated],
  );

  const removeItem = useCallback(
    (productId: number) => {
      if (isAuthenticated) {
        cartService
          .removeServerCartItem(productId)
          .then(setCart)
          .catch((err) => console.error('Remove from cart failed:', err));
      } else {
        setCart(cartService.removeFromCart(productId));
      }
    },
    [isAuthenticated],
  );

  const updateQuantity = useCallback(
    (productId: number, quantity: number) => {
      if (isAuthenticated) {
        cartService
          .updateServerCartItem(productId, quantity)
          .then(setCart)
          .catch((err) => console.error('Update cart quantity failed:', err));
      } else {
        setCart(cartService.updateQuantity(productId, quantity));
      }
    },
    [isAuthenticated],
  );

  const clearCart = useCallback(() => {
    cartService.clearCart();
    setCart(EMPTY_CART);
    if (isAuthenticated) {
      cartService
        .clearServerCart()
        .then(setCart)
        .catch((err) => console.error('Clear cart failed:', err));
    }
  }, [isAuthenticated]);

  const itemCount = cart.items.reduce((sum, item) => sum + item.quantity, 0);

  return (
    <CartContext.Provider
      value={{ cart, itemCount, addItem, removeItem, updateQuantity, clearCart, refreshCart }}
    >
      {children}
    </CartContext.Provider>
  );
}

export function useCart(): CartContextValue {
  const context = useContext(CartContext);
  if (!context) throw new Error('useCart must be used within CartProvider');
  return context;
}

export default CartContext;
