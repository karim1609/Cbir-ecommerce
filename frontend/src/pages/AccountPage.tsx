import React, { useState, useEffect, useCallback } from 'react';
import { Navigate } from 'react-router-dom';
import {
  User,
  Package,
  Settings,
  Edit2,
  Save,
  X,
  Eye,
  EyeOff,
  ChevronDown,
  ChevronUp,
  Trash2,
  Monitor,
  LogOut,
  CreditCard,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import * as authService from '../services/authService';
import * as orderService from '../services/orderService';
import { formatDate, formatPrice } from '../utils/helpers';
import type { Order, UserSession } from '../types';

type Tab = 'profile' | 'orders' | 'settings';

const statusConfig: Record<Order['status'], { label: string; badgeClass: string }> = {
  pending: { label: 'Pending', badgeClass: 'bg-warning text-dark' },
  processing: { label: 'Processing', badgeClass: 'bg-info text-dark' },
  shipped: { label: 'Shipped', badgeClass: 'bg-primary' },
  delivered: { label: 'Delivered', badgeClass: 'bg-success' },
  cancelled: { label: 'Cancelled', badgeClass: 'bg-danger' },
};

const AccountPage: React.FC = () => {
  const { user, isAuthenticated, isLoading, updateProfile, deleteAccount } = useAuth();
  const [activeTab, setActiveTab] = useState<Tab>('profile');

  // Profile
  const [editMode, setEditMode] = useState(false);
  const [profileForm, setProfileForm] = useState({
    firstName: user?.firstName ?? '',
    lastName: user?.lastName ?? '',
    phone: user?.phone ?? '',
    street: user?.address?.street ?? '',
    city: user?.address?.city ?? '',
    state: user?.address?.state ?? '',
    postalCode: user?.address?.postalCode ?? '',
    country: user?.address?.country ?? '',
  });
  const [profileSaving, setProfileSaving] = useState(false);
  const [profileSuccess, setProfileSuccess] = useState(false);
  const [profileError, setProfileError] = useState('');

  // Orders
  const [orders, setOrders] = useState<Order[]>([]);
  const [ordersLoading, setOrdersLoading] = useState(false);
  const [ordersError, setOrdersError] = useState('');
  const [expandedOrder, setExpandedOrder] = useState<number | null>(null);
  const [cancellingOrder, setCancellingOrder] = useState<string | null>(null);

  // Settings & Sessions
  const [pwForm, setPwForm] = useState({ oldPassword: '', newPassword: '', confirmPassword: '' });
  const [showPw, setShowPw] = useState({ old: false, new: false, confirm: false });
  const [pwError, setPwError] = useState('');
  const [pwSuccess, setPwSuccess] = useState(false);
  const [sessions, setSessions] = useState<UserSession[]>([]);
  const [sessionsLoading, setSessionsLoading] = useState(false);
  const [showDeleteModal, setShowDeleteModal] = useState(false);

  useEffect(() => {
    if (user) {
      setProfileForm({
        firstName: user.firstName ?? '',
        lastName: user.lastName ?? '',
        phone: user.phone ?? '',
        street: user.address?.street ?? '',
        city: user.address?.city ?? '',
        state: user.address?.state ?? '',
        postalCode: user.address?.postalCode ?? '',
        country: user.address?.country ?? '',
      });
    }
  }, [user]);

  const loadOrders = useCallback(async () => {
    setOrdersLoading(true);
    setOrdersError('');
    try {
      const list = await orderService.getOrders();
      setOrders(list);
    } catch (err) {
      setOrdersError(err instanceof Error ? err.message : 'Failed to load orders.');
    } finally {
      setOrdersLoading(false);
    }
  }, []);

  const loadSessions = useCallback(async () => {
    setSessionsLoading(true);
    try {
      const list = await authService.getSessions();
      setSessions(list);
    } catch {
      // keep empty
    } finally {
      setSessionsLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!isAuthenticated) return;
    if (activeTab === 'orders') loadOrders();
    if (activeTab === 'settings') loadSessions();
  }, [activeTab, isAuthenticated, loadOrders, loadSessions]);

  if (isLoading) {
    return (
      <div className="d-flex justify-content-center align-items-center" style={{ minHeight: 300 }}>
        <div className="spinner-border text-primary" role="status">
          <span className="visually-hidden">Loading...</span>
        </div>
      </div>
    );
  }

  if (!isAuthenticated || !user) {
    return <Navigate to="/login" replace />;
  }

  const initials = `${user.firstName[0] ?? ''}${user.lastName[0] ?? ''}`.toUpperCase() || 'U';

  const handleProfileSave = async () => {
    setProfileSaving(true);
    setProfileError('');
    try {
      const hasAddressFields =
        profileForm.street.trim() ||
        profileForm.city.trim() ||
        profileForm.postalCode.trim() ||
        profileForm.country.trim();

      await updateProfile({
        firstName: profileForm.firstName,
        lastName: profileForm.lastName,
        phone: profileForm.phone,
        ...(hasAddressFields
          ? {
              address: {
                fullName: `${profileForm.firstName} ${profileForm.lastName}`.trim(),
                phone: profileForm.phone,
                street: profileForm.street,
                city: profileForm.city,
                state: profileForm.state,
                postalCode: profileForm.postalCode,
                country: profileForm.country,
              },
            }
          : {}),
      });
      setEditMode(false);
      setProfileSuccess(true);
      setTimeout(() => setProfileSuccess(false), 3000);
    } catch (err) {
      setProfileError(err instanceof Error ? err.message : 'Failed to save profile.');
    } finally {
      setProfileSaving(false);
    }
  };

  const handleProfileCancel = () => {
    setProfileForm({
      firstName: user.firstName,
      lastName: user.lastName,
      phone: user.phone ?? '',
      street: user.address?.street ?? '',
      city: user.address?.city ?? '',
      state: user.address?.state ?? '',
      postalCode: user.address?.postalCode ?? '',
      country: user.address?.country ?? '',
    });
    setEditMode(false);
    setProfileError('');
  };

  const handleCancelOrder = async (orderNumber: string) => {
    setCancellingOrder(orderNumber);
    try {
      const updated = await orderService.cancelOrder(orderNumber);
      setOrders((prev) => prev.map((o) => (o.orderNumber === orderNumber ? updated : o)));
    } catch (err) {
      setOrdersError(err instanceof Error ? err.message : 'Could not cancel order.');
    } finally {
      setCancellingOrder(null);
    }
  };

  const handlePasswordChange = async (e: React.FormEvent) => {
    e.preventDefault();
    setPwError('');
    setPwSuccess(false);
    if (!pwForm.oldPassword) {
      setPwError('Current password is required');
      return;
    }
    if (pwForm.newPassword.length < 8) {
      setPwError('New password must be at least 8 characters');
      return;
    }
    if (pwForm.newPassword !== pwForm.confirmPassword) {
      setPwError('Passwords do not match');
      return;
    }
    try {
      await authService.changePassword(pwForm);
      setPwSuccess(true);
      setPwForm({ oldPassword: '', newPassword: '', confirmPassword: '' });
      loadSessions();
      setTimeout(() => setPwSuccess(false), 3000);
    } catch (err) {
      setPwError(err instanceof Error ? err.message : 'Failed to update password.');
    }
  };

  const handleRevokeSession = async (sessionId: string) => {
    await authService.revokeSession(sessionId);
    loadSessions();
  };

  const handleRevokeOthers = async () => {
    await authService.revokeOtherSessions();
    loadSessions();
  };

  return (
    <div className="container py-4">
      <div className="row g-4">
        {/* Sidebar */}
        <div className="col-lg-3">
          <div className="card shadow-sm border-0 text-center p-4">
            {user.avatar ? (
              <img
                src={user.avatar}
                alt={`${user.firstName} ${user.lastName}`}
                className="rounded-circle mx-auto mb-3"
                style={{ width: 80, height: 80, objectFit: 'cover' }}
              />
            ) : (
              <div
                className="rounded-circle bg-primary text-white d-flex align-items-center justify-content-center mx-auto mb-3 fs-4 fw-bold"
                style={{ width: 80, height: 80 }}
              >
                {initials}
              </div>
            )}
            <h5 className="fw-bold mb-0">{user.firstName} {user.lastName}</h5>
            <p className="text-muted small">{user.email}</p>
            <p className="text-muted small mb-0">Member since {formatDate(user.createdAt)}</p>
          </div>

          <div className="list-group shadow-sm border-0 mt-3">
            {(['profile', 'orders', 'settings'] as Tab[]).map((tab) => {
              const icons = { profile: <User size={16} />, orders: <Package size={16} />, settings: <Settings size={16} /> };
              const labels = { profile: 'Profile', orders: 'Orders', settings: 'Settings & Sessions' };
              return (
                <button
                  key={tab}
                  className={`list-group-item list-group-item-action d-flex align-items-center gap-2 border-0 ${activeTab === tab ? 'active' : ''}`}
                  onClick={() => setActiveTab(tab)}
                >
                  {icons[tab]}
                  {labels[tab]}
                </button>
              );
            })}
          </div>
        </div>

        {/* Main content */}
        <div className="col-lg-9">
          {/* TAB: Profile */}
          {activeTab === 'profile' && (
            <div className="card shadow-sm border-0">
              <div className="card-header bg-white border-0 d-flex justify-content-between align-items-center">
                <h5 className="fw-bold mb-0">Profile & Saved Address</h5>
                {!editMode ? (
                  <button className="btn btn-outline-primary btn-sm d-flex align-items-center gap-1" onClick={() => setEditMode(true)}>
                    <Edit2 size={14} /> Edit
                  </button>
                ) : (
                  <div className="d-flex gap-2">
                    <button
                      className="btn btn-success btn-sm d-flex align-items-center gap-1"
                      onClick={handleProfileSave}
                      disabled={profileSaving}
                    >
                      {profileSaving ? <span className="spinner-border spinner-border-sm" /> : <Save size={14} />}
                      Save
                    </button>
                    <button className="btn btn-outline-secondary btn-sm d-flex align-items-center gap-1" onClick={handleProfileCancel}>
                      <X size={14} /> Cancel
                    </button>
                  </div>
                )}
              </div>
              <div className="card-body">
                {profileSuccess && <div className="alert alert-success py-2 mb-3">Profile updated successfully!</div>}
                {profileError && <div className="alert alert-danger py-2 mb-3">{profileError}</div>}
                <div className="row g-3">
                  {[
                    { id: 'firstName', label: 'First Name', field: 'firstName' as const },
                    { id: 'lastName', label: 'Last Name', field: 'lastName' as const },
                    { id: 'phone', label: 'Phone', field: 'phone' as const },
                    { id: 'street', label: 'Street Address', field: 'street' as const },
                    { id: 'city', label: 'City', field: 'city' as const },
                    { id: 'state', label: 'State / Region', field: 'state' as const },
                    { id: 'postalCode', label: 'Postal Code', field: 'postalCode' as const },
                    { id: 'country', label: 'Country', field: 'country' as const },
                  ].map(({ id, label, field }) => (
                    <div className="col-md-6" key={id}>
                      <label className="form-label text-muted small fw-semibold">{label}</label>
                      {editMode ? (
                        <input
                          type="text"
                          className="form-control"
                          id={id}
                          value={profileForm[field]}
                          onChange={(e) => setProfileForm((prev) => ({ ...prev, [field]: e.target.value }))}
                        />
                      ) : (
                        <p className="mb-0 fw-semibold">{profileForm[field] || <span className="text-muted fst-italic">Not set</span>}</p>
                      )}
                    </div>
                  ))}
                  <div className="col-md-6">
                    <label className="form-label text-muted small fw-semibold">Email (read-only)</label>
                    <p className="mb-0 fw-semibold">{user.email}</p>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* TAB: Orders */}
          {activeTab === 'orders' && (
            <div className="card shadow-sm border-0">
              <div className="card-header bg-white border-0 d-flex justify-content-between align-items-center">
                <h5 className="fw-bold mb-0">Order History</h5>
                <button className="btn btn-sm btn-outline-secondary" onClick={loadOrders}>Refresh</button>
              </div>
              <div className="card-body p-0">
                {ordersError && <div className="alert alert-danger m-3">{ordersError}</div>}
                {ordersLoading ? (
                  <div className="text-center py-5">
                    <div className="spinner-border text-primary" role="status" />
                  </div>
                ) : orders.length === 0 ? (
                  <div className="text-center py-5 text-muted">
                    <Package size={48} className="mb-3 opacity-50" />
                    <p className="mb-0">No orders placed yet.</p>
                  </div>
                ) : (
                  orders.map((order) => {
                    const statusInfo = statusConfig[order.status];
                    const isExpanded = expandedOrder === order.id;
                    const canCancel = order.status === 'pending' || order.status === 'processing';
                    return (
                      <div key={order.id} className="border-bottom">
                        <button
                          className="w-100 text-start p-3 bg-white border-0 d-flex align-items-center gap-3"
                          onClick={() => setExpandedOrder(isExpanded ? null : order.id)}
                          style={{ cursor: 'pointer' }}
                        >
                          <div className="flex-grow-1">
                            <div className="d-flex flex-wrap align-items-center gap-2 mb-1">
                              <strong>{order.orderNumber}</strong>
                              <span className={`badge ${statusInfo.badgeClass}`}>{statusInfo.label}</span>
                              {order.payment && (
                                <span className="badge bg-light text-dark border d-inline-flex align-items-center gap-1">
                                  <CreditCard size={12} />
                                  {order.payment.paymentMethod === 'cash_on_delivery'
                                    ? `COD (${order.payment.status})`
                                    : `${order.payment.cardBrand || 'Card'} •••• ${order.payment.cardLast4} (${order.payment.status})`}
                                </span>
                              )}
                            </div>
                            <small className="text-muted">
                              {formatDate(order.createdAt)} &bull; {order.items.length} item{order.items.length !== 1 ? 's' : ''}
                            </small>
                          </div>
                          <div className="text-end">
                            <div className="fw-bold">{formatPrice(order.total)}</div>
                            {isExpanded ? <ChevronUp size={16} className="text-muted" /> : <ChevronDown size={16} className="text-muted" />}
                          </div>
                        </button>

                        {isExpanded && (
                          <div className="bg-light p-3">
                            <div className="table-responsive">
                              <table className="table table-sm mb-0 bg-white rounded">
                                <thead className="table-light">
                                  <tr>
                                    <th>Product</th>
                                    <th className="text-center">Qty</th>
                                    <th className="text-end">Unit Price</th>
                                  </tr>
                                </thead>
                                <tbody>
                                  {order.items.map((item) => (
                                    <tr key={item.id}>
                                      <td>{item.product.name}</td>
                                      <td className="text-center">{item.quantity}</td>
                                      <td className="text-end">{formatPrice(item.price)}</td>
                                    </tr>
                                  ))}
                                </tbody>
                                <tfoot className="table-light">
                                  <tr>
                                    <td colSpan={2} className="text-end text-muted">Subtotal / Tax / Shipping</td>
                                    <td className="text-end small">
                                      {formatPrice(order.subtotal)} + {formatPrice(order.tax)} + {formatPrice(order.shipping)}
                                    </td>
                                  </tr>
                                  <tr>
                                    <td colSpan={2} className="text-end fw-semibold">Total</td>
                                    <td className="text-end fw-bold">{formatPrice(order.total)}</td>
                                  </tr>
                                </tfoot>
                              </table>
                            </div>
                            <div className="d-flex justify-content-between align-items-center mt-3 flex-wrap gap-2">
                              <div className="small text-muted">
                                Shipping to: {order.shippingAddress.street}, {order.shippingAddress.city}, {order.shippingAddress.country}
                                {order.payment?.transactionId && (
                                  <span className="ms-2 font-monospace">· Txn: {order.payment.transactionId}</span>
                                )}
                              </div>
                              {canCancel && (
                                <button
                                  className="btn btn-sm btn-outline-danger"
                                  disabled={cancellingOrder === order.orderNumber}
                                  onClick={() => handleCancelOrder(order.orderNumber)}
                                >
                                  {cancellingOrder === order.orderNumber ? 'Cancelling...' : 'Cancel Order'}
                                </button>
                              )}
                            </div>
                          </div>
                        )}
                      </div>
                    );
                  })
                )}
              </div>
            </div>
          )}

          {/* TAB: Settings & Sessions */}
          {activeTab === 'settings' && (
            <div className="d-flex flex-column gap-4">
              {/* Active Sessions */}
              <div className="card shadow-sm border-0">
                <div className="card-header bg-white border-0 d-flex justify-content-between align-items-center flex-wrap gap-2">
                  <h5 className="fw-bold mb-0 d-flex align-items-center gap-2">
                    <Monitor size={18} className="text-primary" />
                    <span>Active Sessions</span>
                  </h5>
                  {sessions.length > 1 && (
                    <button className="btn btn-sm btn-outline-danger d-flex align-items-center gap-1" onClick={handleRevokeOthers}>
                      <LogOut size={14} /> Sign Out Other Devices
                    </button>
                  )}
                </div>
                <div className="card-body">
                  {sessionsLoading ? (
                    <div className="spinner-border spinner-border-sm text-primary" role="status" />
                  ) : sessions.length === 0 ? (
                    <p className="text-muted small mb-0">No active sessions recorded.</p>
                  ) : (
                    <div className="d-flex flex-column gap-2">
                      {sessions.map((s) => (
                        <div key={s.id} className="p-3 rounded border d-flex justify-content-between align-items-center flex-wrap gap-2">
                          <div style={{ maxWidth: '75%' }}>
                            <div className="fw-semibold small d-flex align-items-center gap-2">
                              <span>{s.userAgent || 'Browser Session'}</span>
                              {s.isCurrent && <span className="badge bg-success-subtle text-success">Current</span>}
                            </div>
                            <div className="text-muted" style={{ fontSize: '0.78rem' }}>
                              IP: {s.ipAddress || 'unknown'} · Last active: {formatDate(s.lastActivityAt)}
                            </div>
                          </div>
                          {!s.isCurrent && (
                            <button
                              className="btn btn-sm btn-outline-danger"
                              onClick={() => handleRevokeSession(s.id)}
                            >
                              Revoke
                            </button>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              {/* Change Password */}
              <div className="card shadow-sm border-0">
                <div className="card-header bg-white border-0">
                  <h5 className="fw-bold mb-0">Change Password</h5>
                </div>
                <div className="card-body">
                  {pwError && <div className="alert alert-danger py-2">{pwError}</div>}
                  {pwSuccess && <div className="alert alert-success py-2">Password updated successfully!</div>}
                  <form onSubmit={handlePasswordChange}>
                    {([
                      { id: 'old', label: 'Current Password', field: 'oldPassword' as const },
                      { id: 'new', label: 'New Password', field: 'newPassword' as const },
                      { id: 'confirm', label: 'Confirm New Password', field: 'confirmPassword' as const },
                    ] as const).map(({ id, label, field }) => (
                      <div className="mb-3" key={id}>
                        <label className="form-label fw-semibold">{label}</label>
                        <div className="input-group">
                          <input
                            type={showPw[id] ? 'text' : 'password'}
                            className="form-control border-end-0"
                            value={pwForm[field]}
                            onChange={(e) => setPwForm((prev) => ({ ...prev, [field]: e.target.value }))}
                            autoComplete={id === 'old' ? 'current-password' : 'new-password'}
                          />
                          <button
                            type="button"
                            className="input-group-text bg-light border-start-0"
                            onClick={() => setShowPw((prev) => ({ ...prev, [id]: !prev[id] }))}
                          >
                            {showPw[id] ? <EyeOff size={16} className="text-muted" /> : <Eye size={16} className="text-muted" />}
                          </button>
                        </div>
                      </div>
                    ))}
                    <button type="submit" className="btn btn-primary">Update Password</button>
                  </form>
                </div>
              </div>

              {/* Danger zone */}
              <div className="card shadow-sm border-0 border-danger">
                <div className="card-header bg-white border-0">
                  <h5 className="fw-bold text-danger mb-0">Danger Zone</h5>
                </div>
                <div className="card-body">
                  <p className="text-muted small">
                    Deactivate your account and revoke all active sessions.
                  </p>
                  <button
                    className="btn btn-danger d-flex align-items-center gap-2"
                    onClick={() => setShowDeleteModal(true)}
                  >
                    <Trash2 size={16} />
                    Deactivate Account
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Delete Account Modal */}
      {showDeleteModal && (
        <>
          <div className="modal fade show d-block" tabIndex={-1} role="dialog" aria-modal="true">
            <div className="modal-dialog modal-dialog-centered">
              <div className="modal-content">
                <div className="modal-header border-0">
                  <h5 className="modal-title fw-bold text-danger">Deactivate Account</h5>
                  <button type="button" className="btn-close" onClick={() => setShowDeleteModal(false)} />
                </div>
                <div className="modal-body">
                  <p>Are you sure you want to deactivate your account and revoke all active sessions?</p>
                </div>
                <div className="modal-footer border-0">
                  <button className="btn btn-secondary" onClick={() => setShowDeleteModal(false)}>
                    Cancel
                  </button>
                  <button
                    className="btn btn-danger d-flex align-items-center gap-2"
                    onClick={async () => {
                      await deleteAccount();
                      setShowDeleteModal(false);
                    }}
                  >
                    <Trash2 size={16} />
                    Yes, Deactivate Account
                  </button>
                </div>
              </div>
            </div>
          </div>
          <div className="modal-backdrop fade show" onClick={() => setShowDeleteModal(false)} />
        </>
      )}
    </div>
  );
};

export default AccountPage;
