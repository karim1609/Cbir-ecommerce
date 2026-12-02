import React, { useState, useEffect } from 'react';
import { Link, Navigate } from 'react-router-dom';
import {
  CreditCard,
  Truck,
  ShieldCheck,
  CheckCircle2,
  ArrowLeft,
  AlertCircle,
  Lock,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useCart } from '../context/CartContext';
import * as orderService from '../services/orderService';
import { formatPrice } from '../utils/helpers';
import type { Order } from '../types';

const SANDBOX_PRESETS = [
  { label: 'Sandbox Visa •••• 4242', brand: 'Sandbox Visa', last4: '4242', outcome: 'succeed' as const },
  { label: 'Sandbox Mastercard •••• 5555', brand: 'Sandbox Mastercard', last4: '5555', outcome: 'succeed' as const },
  { label: 'Simulated Decline •••• 0002', brand: 'Sandbox Visa', last4: '0002', outcome: 'fail' as const },
];

export default function CheckoutPage() {
  const { user, isAuthenticated, isLoading } = useAuth();
  const { cart, refreshCart } = useCart();

  const [shippingForm, setShippingForm] = useState({
    fullName: '',
    phone: '',
    street: '',
    city: '',
    state: '',
    postalCode: '',
    country: '',
  });
  const [paymentMethod, setPaymentMethod] = useState<'card' | 'cash_on_delivery'>('card');
  const [selectedPresetIdx, setSelectedPresetIdx] = useState(0);
  const [cardHolder, setCardHolder] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [completedOrder, setCompletedOrder] = useState<Order | null>(null);

  useEffect(() => {
    if (user) {
      setShippingForm({
        fullName: user.address?.fullName || `${user.firstName} ${user.lastName}`.trim(),
        phone: user.address?.phone || user.phone || '',
        street: user.address?.street || '',
        city: user.address?.city || '',
        state: user.address?.state || '',
        postalCode: user.address?.postalCode || '',
        country: user.address?.country || '',
      });
      setCardHolder(`${user.firstName} ${user.lastName}`.trim());
    }
  }, [user]);

  if (isLoading) {
    return (
      <div className="d-flex justify-content-center align-items-center" style={{ minHeight: 320 }}>
        <div className="spinner-border text-primary" role="status" />
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: { pathname: '/checkout' } }} replace />;
  }

  if (completedOrder) {
    return (
      <div className="container py-5">
        <div className="card border-0 shadow-lg rounded-4 mx-auto p-4 p-md-5 text-center" style={{ maxWidth: 620 }}>
          <div
            className="mx-auto mb-3 d-flex align-items-center justify-content-center rounded-circle"
            style={{ width: 72, height: 72, background: '#dcfce7', color: '#16a34a' }}
          >
            <CheckCircle2 size={40} />
          </div>
          <h2 className="fw-bold text-dark mb-1">Order Confirmed!</h2>
          <p className="text-muted mb-4">
            Order <strong>{completedOrder.orderNumber}</strong> has been placed and saved in PostgreSQL.
          </p>

          <div className="bg-light rounded-3 p-3 text-start mb-4 border">
            <div className="row g-2 small">
              <div className="col-6 text-muted">Order Status</div>
              <div className="col-6 fw-bold text-end text-capitalize">{completedOrder.status}</div>
              <div className="col-6 text-muted">Payment Method</div>
              <div className="col-6 fw-bold text-end">
                {completedOrder.payment?.paymentMethod === 'cash_on_delivery'
                  ? 'Cash on Delivery'
                  : `${completedOrder.payment?.cardBrand || 'Sandbox Card'} •••• ${completedOrder.payment?.cardLast4 || '4242'}`}
              </div>
              <div className="col-6 text-muted">Transaction Ref</div>
              <div className="col-6 fw-semibold text-end font-monospace">
                {completedOrder.payment?.transactionId}
              </div>
              <div className="col-6 text-muted">Payment Status</div>
              <div className="col-6 fw-bold text-end text-capitalize">
                {completedOrder.payment?.status}
              </div>
              <div className="col-6 text-muted">Total Paid / Due</div>
              <div className="col-6 fw-bold text-end text-primary fs-6">
                {formatPrice(completedOrder.total)}
              </div>
            </div>
          </div>

          <div className="d-flex justify-content-center gap-3 flex-wrap">
            <Link to="/account" className="btn btn-primary px-4 py-2 fw-semibold" style={{ borderRadius: 10 }}>
              View Order History
            </Link>
            <Link to="/products" className="btn btn-outline-secondary px-4 py-2" style={{ borderRadius: 10 }}>
              Continue Shopping
            </Link>
          </div>
        </div>
      </div>
    );
  }

  if (cart.items.length === 0) {
    return (
      <div className="container py-5 text-center">
        <h3 className="fw-bold mb-2">Your cart is empty</h3>
        <p className="text-muted mb-4">Add items to your cart before proceeding to checkout.</p>
        <Link to="/products" className="btn btn-primary">Browse Products</Link>
      </div>
    );
  }

  const shipping = cart.subtotal >= 50 ? 0 : 9.99;
  const grandTotal = cart.total + shipping;
  const preset = SANDBOX_PRESETS[selectedPresetIdx];

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    if (
      !shippingForm.fullName.trim() ||
      !shippingForm.phone.trim() ||
      !shippingForm.street.trim() ||
      !shippingForm.city.trim() ||
      !shippingForm.postalCode.trim() ||
      !shippingForm.country.trim()
    ) {
      setError('Please complete all required shipping address fields.');
      return;
    }

    setSubmitting(true);
    try {
      const order = await orderService.checkout({
        shippingAddress: {
          fullName: shippingForm.fullName.trim(),
          phone: shippingForm.phone.trim(),
          street: shippingForm.street.trim(),
          city: shippingForm.city.trim(),
          state: shippingForm.state.trim(),
          postalCode: shippingForm.postalCode.trim(),
          country: shippingForm.country.trim(),
        },
        paymentMethod,
        ...(paymentMethod === 'card'
          ? {
              cardBrand: preset.brand,
              cardLast4: preset.last4,
              simulateOutcome: preset.outcome,
            }
          : {}),
      });
      setCompletedOrder(order);
      await refreshCart();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Checkout failed. Please try again.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="container py-5">
      <div className="d-flex align-items-center gap-3 mb-4">
        <Link to="/cart" className="btn btn-outline-secondary btn-sm d-flex align-items-center gap-1">
          <ArrowLeft size={16} /> Back to Cart
        </Link>
        <h1 className="fw-bold mb-0 fs-3">Checkout & Payment</h1>
      </div>

      {error && (
        <div className="alert alert-danger d-flex align-items-center gap-2 mb-4" role="alert">
          <AlertCircle size={18} />
          <span>{error}</span>
        </div>
      )}

      <form onSubmit={handleSubmit}>
        <div className="row g-4">
          {/* Left Column: Shipping & Payment */}
          <div className="col-lg-8">
            {/* Shipping Card */}
            <div className="card border-0 shadow-sm rounded-4 p-4 mb-4">
              <h5 className="fw-bold mb-3 d-flex align-items-center gap-2">
                <Truck size={20} className="text-primary" />
                <span>1. Shipping Address</span>
              </h5>
              <div className="row g-3">
                <div className="col-md-6">
                  <label className="form-label fw-semibold">Full Name *</label>
                  <input
                    type="text"
                    className="form-control"
                    required
                    value={shippingForm.fullName}
                    onChange={(e) => setShippingForm((p) => ({ ...p, fullName: e.target.value }))}
                  />
                </div>
                <div className="col-md-6">
                  <label className="form-label fw-semibold">Phone *</label>
                  <input
                    type="tel"
                    className="form-control"
                    required
                    placeholder="+212 600 000 000"
                    value={shippingForm.phone}
                    onChange={(e) => setShippingForm((p) => ({ ...p, phone: e.target.value }))}
                  />
                </div>
                <div className="col-12">
                  <label className="form-label fw-semibold">Street Address *</label>
                  <input
                    type="text"
                    className="form-control"
                    required
                    value={shippingForm.street}
                    onChange={(e) => setShippingForm((p) => ({ ...p, street: e.target.value }))}
                  />
                </div>
                <div className="col-md-4">
                  <label className="form-label fw-semibold">City *</label>
                  <input
                    type="text"
                    className="form-control"
                    required
                    value={shippingForm.city}
                    onChange={(e) => setShippingForm((p) => ({ ...p, city: e.target.value }))}
                  />
                </div>
                <div className="col-md-4">
                  <label className="form-label fw-semibold">State / Region</label>
                  <input
                    type="text"
                    className="form-control"
                    value={shippingForm.state}
                    onChange={(e) => setShippingForm((p) => ({ ...p, state: e.target.value }))}
                  />
                </div>
                <div className="col-md-4">
                  <label className="form-label fw-semibold">Postal Code *</label>
                  <input
                    type="text"
                    className="form-control"
                    required
                    value={shippingForm.postalCode}
                    onChange={(e) => setShippingForm((p) => ({ ...p, postalCode: e.target.value }))}
                  />
                </div>
                <div className="col-12">
                  <label className="form-label fw-semibold">Country *</label>
                  <input
                    type="text"
                    className="form-control"
                    required
                    value={shippingForm.country}
                    onChange={(e) => setShippingForm((p) => ({ ...p, country: e.target.value }))}
                  />
                </div>
              </div>
            </div>

            {/* Payment Method Card */}
            <div className="card border-0 shadow-sm rounded-4 p-4">
              <h5 className="fw-bold mb-3 d-flex align-items-center gap-2">
                <CreditCard size={20} className="text-primary" />
                <span>2. Payment Method</span>
              </h5>

              <div className="row g-3 mb-3">
                <div className="col-md-6">
                  <button
                    type="button"
                    onClick={() => setPaymentMethod('card')}
                    className={`w-100 p-3 rounded-3 text-start border ${
                      paymentMethod === 'card'
                        ? 'border-primary bg-primary-subtle'
                        : 'border-secondary-subtle bg-white'
                    }`}
                  >
                    <div className="fw-bold d-flex align-items-center gap-2">
                      <CreditCard size={18} className="text-primary" />
                      <span>Sandbox Card Payment</span>
                    </div>
                    <small className="text-muted d-block mt-1">
                      Simulated instant test card processing (no real charge).
                    </small>
                  </button>
                </div>

                <div className="col-md-6">
                  <button
                    type="button"
                    onClick={() => setPaymentMethod('cash_on_delivery')}
                    className={`w-100 p-3 rounded-3 text-start border ${
                      paymentMethod === 'cash_on_delivery'
                        ? 'border-primary bg-primary-subtle'
                        : 'border-secondary-subtle bg-white'
                    }`}
                  >
                    <div className="fw-bold d-flex align-items-center gap-2">
                      <Truck size={18} className="text-primary" />
                      <span>Cash on Delivery (COD)</span>
                    </div>
                    <small className="text-muted d-block mt-1">
                      Pay in cash when your order arrives.
                    </small>
                  </button>
                </div>
              </div>

              {paymentMethod === 'card' && (
                <div className="p-3 rounded-3 bg-light border">
                  <div className="d-flex align-items-center gap-2 text-primary small fw-semibold mb-3">
                    <Lock size={14} />
                    <span>
                      Sandbox Mode: Only masked test card metadata ({preset.brand} •••• {preset.last4}) is sent. Full card numbers & CVV are never transmitted or stored.
                    </span>
                  </div>

                  <div className="mb-3">
                    <label className="form-label small fw-semibold">Cardholder Name</label>
                    <input
                      type="text"
                      className="form-control form-control-sm"
                      value={cardHolder}
                      onChange={(e) => setCardHolder(e.target.value)}
                      required
                    />
                  </div>

                  <label className="form-label small fw-semibold">Select Test Card Outcome</label>
                  <div className="d-flex flex-column gap-2">
                    {SANDBOX_PRESETS.map((item, idx) => (
                      <label
                        key={item.label}
                        className="d-flex align-items-center gap-2 p-2 rounded bg-white border cursor-pointer"
                      >
                        <input
                          type="radio"
                          name="sandboxPreset"
                          checked={selectedPresetIdx === idx}
                          onChange={() => setSelectedPresetIdx(idx)}
                        />
                        <span className="small fw-semibold">{item.label}</span>
                        <span
                          className={`badge ms-auto ${
                            item.outcome === 'succeed' ? 'bg-success-subtle text-success' : 'bg-danger-subtle text-danger'
                          }`}
                        >
                          {item.outcome === 'succeed' ? 'Approves' : 'Declines'}
                        </span>
                      </label>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Right Column: Order Summary */}
          <div className="col-lg-4">
            <div className="card border-0 shadow-sm rounded-4 p-4" style={{ position: 'sticky', top: 100 }}>
              <h5 className="fw-bold mb-3">Order Summary</h5>

              <div className="d-flex flex-column gap-2 mb-3" style={{ maxHeight: 240, overflowY: 'auto' }}>
                {cart.items.map((item) => (
                  <div key={item.id} className="d-flex justify-content-between align-items-center small">
                    <span className="text-truncate me-2">
                      {item.quantity} × {item.product.name}
                    </span>
                    <span className="fw-semibold text-nowrap">
                      {formatPrice(item.product.price * item.quantity)}
                    </span>
                  </div>
                ))}
              </div>

              <hr />
              <div className="d-flex justify-content-between mb-2 small">
                <span className="text-muted">Subtotal</span>
                <span>{formatPrice(cart.subtotal)}</span>
              </div>
              <div className="d-flex justify-content-between mb-2 small">
                <span className="text-muted">Tax (10%)</span>
                <span>{formatPrice(cart.tax)}</span>
              </div>
              <div className="d-flex justify-content-between mb-3 small">
                <span className="text-muted">Shipping</span>
                <span>{shipping === 0 ? <span className="text-success fw-semibold">Free</span> : formatPrice(shipping)}</span>
              </div>
              <hr />
              <div className="d-flex justify-content-between mb-4">
                <span className="fw-bold fs-5">Total</span>
                <span className="fw-bold fs-5 text-primary">{formatPrice(grandTotal)}</span>
              </div>

              <button
                type="submit"
                disabled={submitting}
                className="btn btn-primary w-100 py-3 fw-bold mb-3"
                style={{ borderRadius: 12 }}
              >
                {submitting
                  ? 'Processing Order...'
                  : paymentMethod === 'card'
                    ? `Pay ${formatPrice(grandTotal)} (Sandbox)`
                    : `Place COD Order (${formatPrice(grandTotal)})`}
              </button>

              <div className="d-flex align-items-center justify-content-center gap-2 text-muted small">
                <ShieldCheck size={15} className="text-success" />
                <span>Atomic stock reservation & HttpOnly session security</span>
              </div>
            </div>
          </div>
        </div>
      </form>
    </div>
  );
}
