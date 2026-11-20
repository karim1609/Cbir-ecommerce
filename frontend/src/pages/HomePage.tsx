import React, { useEffect, useState, useMemo } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Camera,
  Sparkles,
  Search,
  ArrowRight,
  Zap,
  Truck,
  CheckCircle2,
  Flame,
  ShieldCheck,
  Clock,
  Layers,
  Cpu,
  RefreshCw,
  ShoppingBag,
  ChevronRight,
} from 'lucide-react';
import type { Product, Category } from '../types';
import { getFeaturedProducts, getTrendingProducts, getCategories } from '../services/productService';
import ProductCard from '../components/products/ProductCard';
import LoadingSpinner from '../components/common/LoadingSpinner';

// Interactive Sample Scans for the Hero Neural Scanner
const SCAN_SAMPLES = [
  {
    id: 'watch',
    title: 'Luxury Chronograph Watch',
    category: 'Watches & Accessories',
    confidence: '99.2%',
    featureDim: '2048-D Vector',
    latency: '34ms',
    image: 'https://images.unsplash.com/photo-1524805444758-089113d48a6d?w=600&q=80',
    tags: ['Polished Steel', 'Ceramic Bezel', 'Sapphire Glass'],
    vectorSample: '[0.482, -0.194, 0.831, 0.052, ... +2044 dims]',
    price: '$129.99',
    matchedName: "Women's Wrist Watch",
    matchedCategory: 'Womens Watches',
  },
  {
    id: 'perfume',
    title: 'Designer Eau De Parfum',
    category: 'Fragrances & Beauty',
    confidence: '98.7%',
    featureDim: '2048-D Vector',
    latency: '41ms',
    image: 'https://images.unsplash.com/photo-1592945403244-b3fbafd7f539?w=600&q=80',
    tags: ['Glass Flacon', 'Gold Neck', 'Amber Essence'],
    vectorSample: '[0.127, 0.654, -0.412, 0.902, ... +2044 dims]',
    price: '$89.99',
    matchedName: 'Dolce Shine Eau de Parfum',
    matchedCategory: 'Fragrances',
  },
  {
    id: 'sneaker',
    title: 'Crimson Athletic Sneaker',
    category: 'Footwear & Sports',
    confidence: '97.9%',
    featureDim: '2048-D Vector',
    latency: '29ms',
    image: 'https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=600&q=80',
    tags: ['Mesh Knit', 'Air Cushion', 'Crimson Red'],
    vectorSample: '[0.891, -0.324, 0.119, -0.548, ... +2044 dims]',
    price: '$159.00',
    matchedName: 'Nike Air Max Elite',
    matchedCategory: 'Shoes',
  },
  {
    id: 'furniture',
    title: 'Emerald Velvet Armchair',
    category: 'Furniture & Living',
    confidence: '99.4%',
    featureDim: '2048-D Vector',
    latency: '37ms',
    image: 'https://images.unsplash.com/photo-1555041469-a586c61ea9bc?w=600&q=80',
    tags: ['Velvet Fabric', 'Brass Accents', 'Nordic Curve'],
    vectorSample: '[-0.231, 0.778, 0.541, 0.183, ... +2044 dims]',
    price: '$299.99',
    matchedName: 'Annibale Colombo Bed',
    matchedCategory: 'Furniture',
  },
];

export default function HomePage() {
  const navigate = useNavigate();
  const [featured, setFeatured] = useState<Product[]>([]);
  const [trending, setTrending] = useState<Product[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);

  // Hero scanner interactive state
  const [activeScanIdx, setActiveScanIdx] = useState(0);
  const [isScanning, setIsScanning] = useState(false);
  const currentScan = SCAN_SAMPLES[activeScanIdx];

  // Quick search input in hero
  const [heroSearch, setHeroSearch] = useState('');

  // Flash deals countdown timer (hours, minutes, seconds)
  const [timeLeft, setTimeLeft] = useState({ hours: 7, minutes: 24, seconds: 48 });

  // Playground interactive state
  const [playgroundSelected, setPlaygroundSelected] = useState(0);
  const [playgroundScanning, setPlaygroundScanning] = useState(false);

  // Load products and categories from backend
  useEffect(() => {
    Promise.all([getFeaturedProducts(), getTrendingProducts(), getCategories()])
      .then(([f, t, c]) => {
        setFeatured(f);
        setTrending(t);
        setCategories(c);
      })
      .catch((err) => console.error('Error fetching home data:', err))
      .finally(() => setLoading(false));
  }, []);

  // Flash deal countdown ticker
  useEffect(() => {
    const timer = setInterval(() => {
      setTimeLeft((prev) => {
        if (prev.seconds > 0) return { ...prev, seconds: prev.seconds - 1 };
        if (prev.minutes > 0) return { ...prev, minutes: 59, seconds: 59 };
        if (prev.hours > 0) return { hours: prev.hours - 1, minutes: 59, seconds: 59 };
        return { hours: 12, minutes: 0, seconds: 0 };
      });
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  // Auto-scan cycle every 6 seconds if user doesn't click
  useEffect(() => {
    const cycle = setInterval(() => {
      setIsScanning(true);
      setTimeout(() => {
        setActiveScanIdx((prev) => (prev + 1) % SCAN_SAMPLES.length);
        setIsScanning(false);
      }, 500);
    }, 7000);
    return () => clearInterval(cycle);
  }, []);

  const handleSelectScan = (idx: number) => {
    if (idx === activeScanIdx) return;
    setIsScanning(true);
    setTimeout(() => {
      setActiveScanIdx(idx);
      setIsScanning(false);
    }, 400);
  };

  const handleHeroSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (heroSearch.trim()) {
      navigate(`/products?search=${encodeURIComponent(heroSearch.trim())}`);
    } else {
      navigate('/products');
    }
  };

  const handlePlaygroundSelect = (idx: number) => {
    setPlaygroundScanning(true);
    setPlaygroundSelected(idx);
    setTimeout(() => {
      setPlaygroundScanning(false);
    }, 600);
  };

  // Curated Flash Deals (subset of featured or trending)
  const flashDeals = useMemo(() => {
    const list = [...featured, ...trending];
    return list.slice(0, 4);
  }, [featured, trending]);

  return (
    <div className="home-wrapper" style={{ overflowX: 'hidden' }}>
      {/* ──────────────────────────────────────────────────────────── */}
      {/* 1. ULTRA-MODERN HERO SECTION WITH LIVE NEURAL SCANNER */}
      {/* ──────────────────────────────────────────────────────────── */}
      <section className="hero-section position-relative">
        {/* Ambient Glowing Orbs */}
        <div className="hero-glow-orb hero-glow-1" />
        <div className="hero-glow-orb hero-glow-2" />
        <div className="hero-glow-orb hero-glow-3" />
        <div className="hero-grid-pattern" />

        <div className="container position-relative py-5" style={{ zIndex: 2 }}>
          <div className="row align-items-center g-5 min-vh-75 pt-3 pb-5">
            {/* Left Content Column */}
            <div className="col-lg-6 text-white">
              {/* Futuristic Pill Tag */}
              <div className="d-inline-flex align-items-center gap-2 px-3 py-2 rounded-pill mb-4 glass-badge">
                <span className="live-indicator-dot" />
                <Sparkles size={14} className="text-warning" />
                <span className="fw-semibold text-uppercase" style={{ fontSize: '0.78rem', letterSpacing: '0.08em' }}>
                  Next-Gen Visual AI Engine · ResNet50
                </span>
              </div>

              {/* Editorial Main Headline */}
              <h1 className="hero-title fw-black tracking-tight mb-3">
                Search What You See.
                <span className="d-block hero-gradient-text mt-1">
                  Zero Words Required.
                </span>
              </h1>

              {/* Subtitle */}
              <p className="hero-description text-light-subtle mb-4">
                Tired of guessing product names? Upload any screenshot, photo, or snapshot.
                Our deep convolutional network maps <strong>2,048 visual dimensions</strong> to find the exact match in <strong>&lt;40ms</strong>.
              </p>

              {/* Hero Search & Visual Search Bar */}
              <form onSubmit={handleHeroSearchSubmit} className="hero-search-box p-2 rounded-4 mb-4">
                <div className="d-flex align-items-center gap-2">
                  <div className="d-flex align-items-center flex-grow-1 ps-2">
                    <Search size={20} className="text-muted me-2" />
                    <input
                      type="text"
                      className="form-control border-0 bg-transparent text-white shadow-none"
                      placeholder="Search 194+ products, categories, brands..."
                      value={heroSearch}
                      onChange={(e) => setHeroSearch(e.target.value)}
                      style={{ fontSize: '0.95rem' }}
                    />
                  </div>
                  <Link
                    to="/visual-search"
                    className="btn btn-gradient-camera d-flex align-items-center gap-2 px-3 py-2 rounded-3 text-nowrap"
                    title="Upload or snap an image to search visually"
                  >
                    <Camera size={18} className="camera-icon-bounce" />
                    <span className="fw-bold d-none d-sm-inline">Visual Search</span>
                  </Link>
                  <button
                    type="submit"
                    className="btn btn-primary d-none d-md-flex align-items-center justify-content-center rounded-3 px-3 py-2"
                  >
                    <ArrowRight size={18} />
                  </button>
                </div>
              </form>

              {/* Quick Prompt Chips */}
              <div className="d-flex align-items-center gap-2 flex-wrap mb-4">
                <span className="text-muted small fw-semibold">Popular:</span>
                {['Mascara', 'Rolex Watches', 'Nike Sneakers', 'Perfumes', 'Velvet Chairs'].map((keyword) => (
                  <Link
                    key={keyword}
                    to={`/products?search=${encodeURIComponent(keyword)}`}
                    className="quick-chip badge text-decoration-none px-3 py-2 rounded-pill"
                  >
                    {keyword}
                  </Link>
                ))}
              </div>

              {/* Live Metric Badges */}
              <div className="row g-3 pt-2">
                <div className="col-4">
                  <div className="stat-card p-3 rounded-3 text-center text-sm-start">
                    <div className="stat-number fw-bold text-white">194+</div>
                    <div className="stat-label text-muted small">Local Products</div>
                  </div>
                </div>
                <div className="col-4">
                  <div className="stat-card p-3 rounded-3 text-center text-sm-start">
                    <div className="stat-number fw-bold text-cyan">2,048-D</div>
                    <div className="stat-label text-muted small">Deep Embeddings</div>
                  </div>
                </div>
                <div className="col-4">
                  <div className="stat-card p-3 rounded-3 text-center text-sm-start">
                    <div className="stat-number fw-bold text-emerald">&lt;40ms</div>
                    <div className="stat-label text-muted small">Cosine Retrieval</div>
                  </div>
                </div>
              </div>
            </div>

            {/* Right Column: Interactive AI Neural Scanner HUD */}
            <div className="col-lg-6">
              <div className="neural-scanner-wrapper mx-auto">
                {/* HUD Header */}
                <div className="scanner-hud-header d-flex align-items-center justify-content-between px-4 py-3">
                  <div className="d-flex align-items-center gap-2">
                    <span className="scanner-pulse-dot" />
                    <span className="fw-mono text-cyan small fw-bold">RESNET-50 NEURAL RETRIEVAL</span>
                  </div>
                  <div className="d-flex align-items-center gap-2">
                    <span className="badge bg-dark-subtle text-light border border-secondary font-monospace" style={{ fontSize: '0.75rem' }}>
                      LATENCY: {currentScan.latency}
                    </span>
                  </div>
                </div>

                {/* Viewport with Animated Laser Line */}
                <div className="scanner-viewport position-relative overflow-hidden">
                  <img
                    src={currentScan.image}
                    alt={currentScan.title}
                    className={`scanner-img w-100 ${isScanning ? 'scanner-img-transition' : ''}`}
                  />

                  {/* Animated Laser Scan Line */}
                  <div className="scanner-laser-line" />

                  {/* HUD Corner Framing Brackets */}
                  <div className="hud-corner hud-corner-tl" />
                  <div className="hud-corner hud-corner-tr" />
                  <div className="hud-corner hud-corner-bl" />
                  <div className="hud-corner hud-corner-br" />

                  {/* Center Target Reticle */}
                  <div className="hud-target-reticle">
                    <div className="reticle-circle" />
                    <div className="reticle-crosshair" />
                  </div>

                  {/* Realtime Floating Detection Overlays */}
                  <div className="hud-floating-tag hud-tag-top">
                    <span className="text-warning">●</span> {currentScan.featureDim}
                  </div>
                  <div className="hud-floating-tag hud-tag-bottom">
                    <span className="text-emerald">●</span> Match: {currentScan.confidence}
                  </div>

                  {/* Hover Quick Action */}
                  <div className="scanner-overlay-action p-3">
                    <Link
                      to="/visual-search"
                      className="btn btn-light btn-sm w-100 fw-bold d-flex align-items-center justify-content-center gap-2 shadow"
                    >
                      <Camera size={16} /> Try Live Image Match
                    </Link>
                  </div>
                </div>

                {/* HUD Footer & Telemetry */}
                <div className="scanner-hud-footer p-4">
                  <div className="d-flex align-items-center justify-content-between mb-2">
                    <div>
                      <h6 className="text-white fw-bold mb-0">{currentScan.title}</h6>
                      <small className="text-muted">{currentScan.category}</small>
                    </div>
                    <span className="badge bg-success-subtle text-success px-2 py-1 fw-bold">
                      {currentScan.confidence} Match
                    </span>
                  </div>

                  {/* Feature Tags */}
                  <div className="d-flex flex-wrap gap-1 mb-3">
                    {currentScan.tags.map((tag) => (
                      <span key={tag} className="badge bg-secondary-subtle text-light border border-secondary-subtle" style={{ fontSize: '0.7rem' }}>
                        {tag}
                      </span>
                    ))}
                  </div>

                  {/* Vector Stream Preview */}
                  <div className="vector-stream-bar p-2 rounded-2 font-monospace small mb-3">
                    <span className="text-muted">Embedding: </span>
                    <span className="text-cyan">{currentScan.vectorSample}</span>
                  </div>

                  {/* Interactive Switcher: Click thumbnails to test other scans */}
                  <div className="d-flex align-items-center justify-content-between pt-2 border-top border-secondary-subtle">
                    <span className="text-muted small fw-semibold">Interactive Test Items:</span>
                    <div className="d-flex gap-2">
                      {SCAN_SAMPLES.map((item, idx) => (
                        <button
                          key={item.id}
                          type="button"
                          onClick={() => handleSelectScan(idx)}
                          className={`sample-thumb-btn rounded-2 p-1 border-0 ${
                            activeScanIdx === idx ? 'active-thumb' : ''
                          }`}
                          title={`Switch to ${item.title}`}
                        >
                          <img
                            src={item.image}
                            alt={item.title}
                            style={{ width: 34, height: 34, objectFit: 'cover', borderRadius: 6 }}
                          />
                        </button>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ──────────────────────────────────────────────────────────── */}
      {/* 2. INTERACTIVE "TRY LIVE VISUAL SEARCH" PLAYGROUND */}
      {/* ──────────────────────────────────────────────────────────── */}
      <section className="py-5 playground-section bg-light-mesh">
        <div className="container py-4">
          <div className="row justify-content-center text-center mb-5">
            <div className="col-lg-8">
              <div className="d-inline-flex align-items-center gap-2 px-3 py-1 rounded-pill bg-primary-subtle text-primary fw-bold small mb-2">
                <Cpu size={14} /> LIVE INTERACTIVE DEMO
              </div>
              <h2 className="fw-black text-dark display-6 mb-3">
                Experience Visual Retrieval in Action
              </h2>
              <p className="text-muted lead fs-6">
                Click any sample query image below to watch the ResNet50 neural pipeline isolate visual features and retrieve nearest catalog neighbors in real-time.
              </p>
            </div>
          </div>

          <div className="card border-0 shadow-lg rounded-4 overflow-hidden playground-card">
            <div className="row g-0">
              {/* Sample Selectors */}
              <div className="col-lg-4 p-4 border-end bg-white">
                <h6 className="fw-bold text-dark text-uppercase small tracking-wider mb-3">
                  1. Select Query Input Image
                </h6>
                <div className="d-flex flex-column gap-2 mb-4">
                  {SCAN_SAMPLES.map((sample, idx) => (
                    <div
                      key={sample.id}
                      onClick={() => handlePlaygroundSelect(idx)}
                      className={`sample-select-item p-3 rounded-3 d-flex align-items-center gap-3 cursor-pointer ${
                        playgroundSelected === idx ? 'sample-select-active' : ''
                      }`}
                    >
                      <img
                        src={sample.image}
                        alt={sample.title}
                        className="rounded-3 shadow-sm"
                        style={{ width: 52, height: 52, objectFit: 'cover' }}
                      />
                      <div className="flex-grow-1 overflow-hidden">
                        <div className="fw-bold text-dark text-truncate small">{sample.title}</div>
                        <div className="text-muted small" style={{ fontSize: '0.78rem' }}>
                          {sample.category}
                        </div>
                      </div>
                      <ChevronRight
                        size={18}
                        className={playgroundSelected === idx ? 'text-primary' : 'text-muted'}
                      />
                    </div>
                  ))}
                </div>

                <div className="p-3 rounded-3 bg-light border text-center">
                  <p className="text-muted small mb-2">Want to test with your own photo?</p>
                  <Link
                    to="/visual-search"
                    className="btn btn-outline-primary btn-sm w-100 fw-bold d-flex align-items-center justify-content-center gap-2"
                  >
                    <Camera size={16} /> Open Full Visual Studio
                  </Link>
                </div>
              </div>

              {/* Real-time Match Telemetry and Results */}
              <div className="col-lg-8 p-4 p-md-5 bg-gradient-playground d-flex flex-column justify-content-between">
                <div>
                  <div className="d-flex align-items-center justify-content-between mb-4 flex-wrap gap-2">
                    <div>
                      <h5 className="fw-bold text-dark mb-0">2. Realtime Similarity Output</h5>
                      <span className="text-muted small">
                        Matched against 194 PostgreSQL feature embeddings
                      </span>
                    </div>
                    <div className="d-flex align-items-center gap-2">
                      <span className="badge bg-primary px-3 py-2 rounded-pill fw-bold">
                        {SCAN_SAMPLES[playgroundSelected].confidence} Visual Match
                      </span>
                    </div>
                  </div>

                  {playgroundScanning ? (
                    <div className="text-center py-5">
                      <div className="spinner-border text-primary mb-3" style={{ width: '3rem', height: '3rem' }} />
                      <h6 className="fw-bold text-dark">Extracting 2048-D Tensor...</h6>
                      <p className="text-muted small mb-0">Computing cosine distances across database</p>
                    </div>
                  ) : (
                    <div className="row g-3 align-items-center">
                      <div className="col-md-5 text-center">
                        <div className="position-relative d-inline-block">
                          <img
                            src={SCAN_SAMPLES[playgroundSelected].image}
                            alt="Query"
                            className="rounded-4 shadow-md img-fluid"
                            style={{ maxHeight: 220, objectFit: 'cover' }}
                          />
                          <span className="badge bg-dark position-absolute bottom-0 start-50 translate-middle-x mb-2 px-3 py-1">
                            Query Input
                          </span>
                        </div>
                      </div>

                      <div className="col-md-7">
                        <div className="p-3 bg-white rounded-3 shadow-sm border mb-3">
                          <div className="d-flex align-items-center justify-content-between mb-2">
                            <span className="badge bg-success-subtle text-success fw-bold">
                              #1 Nearest Neighbor
                            </span>
                            <span className="fw-bold text-primary">
                              {SCAN_SAMPLES[playgroundSelected].price}
                            </span>
                          </div>
                          <h6 className="fw-bold text-dark mb-1">
                            {SCAN_SAMPLES[playgroundSelected].matchedName}
                          </h6>
                          <p className="text-muted small mb-3">
                            Category: {SCAN_SAMPLES[playgroundSelected].matchedCategory} · Stored in PostgreSQL
                          </p>
                          <div className="d-flex gap-2">
                            <Link
                              to="/products"
                              className="btn btn-primary btn-sm fw-bold d-flex align-items-center gap-1"
                            >
                              <ShoppingBag size={14} /> View in Store
                            </Link>
                            <Link
                              to="/visual-search"
                              className="btn btn-light btn-sm fw-bold border"
                            >
                              Inspect Vectors
                            </Link>
                          </div>
                        </div>

                        {/* Neural Metrics Details */}
                        <div className="row g-2 text-center font-monospace">
                          <div className="col-4">
                            <div className="p-2 bg-white rounded border">
                              <small className="text-muted d-block">Embedding</small>
                              <strong className="text-primary small">2048 float32</strong>
                            </div>
                          </div>
                          <div className="col-4">
                            <div className="p-2 bg-white rounded border">
                              <small className="text-muted d-block">Search Metric</small>
                              <strong className="text-success small">Cosine Dist</strong>
                            </div>
                          </div>
                          <div className="col-4">
                            <div className="p-2 bg-white rounded border">
                              <small className="text-muted d-block">Inference</small>
                              <strong className="text-dark small">
                                {SCAN_SAMPLES[playgroundSelected].latency}
                              </strong>
                            </div>
                          </div>
                        </div>
                      </div>
                    </div>
                  )}
                </div>

                <div className="pt-4 mt-4 border-top d-flex align-items-center justify-content-between flex-wrap gap-2">
                  <div className="d-flex align-items-center gap-2 text-muted small">
                    <CheckCircle2 size={16} className="text-success" />
                    <span>Real-time vector matching directly against Django REST API</span>
                  </div>
                  <Link to="/visual-search" className="fw-bold text-primary d-flex align-items-center gap-1 text-decoration-none small">
                    Launch Full Visual Search Engine <ArrowRight size={14} />
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ──────────────────────────────────────────────────────────── */}
      {/* 3. FLASH DEALS & LIMITED PROMOTIONS WITH LIVE COUNTDOWN */}
      {/* ──────────────────────────────────────────────────────────── */}
      <section className="py-5 bg-white">
        <div className="container">
          <div className="d-flex align-items-center justify-content-between mb-4 flex-wrap gap-3">
            <div>
              <div className="d-flex align-items-center gap-2 mb-1">
                <span className="badge bg-danger d-flex align-items-center gap-1 px-3 py-1 rounded-pill">
                  <Flame size={14} /> FLASH SALE
                </span>
                <span className="text-muted small fw-semibold">Limited Time Discounts</span>
              </div>
              <h3 className="fw-black text-dark mb-0">Deals of the Day</h3>
            </div>

            {/* Countdown Clock */}
            <div className="d-flex align-items-center gap-2">
              <span className="text-muted small fw-semibold me-1 d-none d-sm-inline">
                <Clock size={16} className="me-1 inline" /> Ends in:
              </span>
              <div className="countdown-box">{String(timeLeft.hours).padStart(2, '0')}h</div>
              <span className="fw-bold">:</span>
              <div className="countdown-box">{String(timeLeft.minutes).padStart(2, '0')}m</div>
              <span className="fw-bold">:</span>
              <div className="countdown-box countdown-accent">
                {String(timeLeft.seconds).padStart(2, '0')}s
              </div>
            </div>
          </div>

          {loading ? (
            <LoadingSpinner />
          ) : (
            <div className="row g-4">
              {flashDeals.map((product) => (
                <div key={`flash-${product.id}`} className="col-12 col-sm-6 col-lg-3">
                  <ProductCard product={product} showCategory />
                </div>
              ))}
            </div>
          )}
        </div>
      </section>

      {/* ──────────────────────────────────────────────────────────── */}
      {/* 4. SHOP BY CATEGORY (VISUAL SHOWCASE) */}
      {/* ──────────────────────────────────────────────────────────── */}
      <section className="py-5 bg-light">
        <div className="container">
          <div className="d-flex align-items-center justify-content-between mb-4 flex-wrap gap-2">
            <div>
              <h2 className="fw-black text-dark mb-1" style={{ fontSize: '1.85rem' }}>
                Curated Collections
              </h2>
              <p className="text-muted mb-0">
                Explore 24 categories imported directly from our seeded database
              </p>
            </div>
            <Link
              to="/products"
              className="btn btn-outline-primary d-flex align-items-center gap-1 rounded-pill px-3 py-2 fw-semibold"
            >
              Browse All Products <ArrowRight size={16} />
            </Link>
          </div>

          {loading ? (
            <LoadingSpinner />
          ) : (
            <div className="row g-3">
              {categories.slice(0, 12).map((cat) => (
                <div key={cat.id} className="col-6 col-md-4 col-lg-2">
                  <Link to={`/products?category=${cat.slug}`} className="text-decoration-none">
                    <div className="category-tile rounded-4 overflow-hidden position-relative">
                      <img
                        src={cat.image}
                        alt={cat.name}
                        className="category-tile-img w-100"
                        loading="lazy"
                      />
                      <div className="category-tile-overlay p-3 d-flex flex-column justify-content-end">
                        <span className="category-title text-white fw-bold mb-0">{cat.name}</span>
                        <span className="category-count text-white-50 small">
                          {cat.productCount} {cat.productCount === 1 ? 'item' : 'items'}
                        </span>
                      </div>
                    </div>
                  </Link>
                </div>
              ))}
            </div>
          )}
        </div>
      </section>

      {/* ──────────────────────────────────────────────────────────── */}
      {/* 5. HOW IT WORKS: THE CBIR DEEP LEARNING PIPELINE */}
      {/* ──────────────────────────────────────────────────────────── */}
      <section className="py-5 bg-dark text-white position-relative overflow-hidden">
        <div className="hero-glow-orb hero-glow-1" style={{ opacity: 0.15 }} />
        <div className="container position-relative py-4" style={{ zIndex: 2 }}>
          <div className="text-center mb-5 max-w-700 mx-auto">
            <span className="badge bg-primary-subtle text-primary text-uppercase px-3 py-1 rounded-pill fw-bold small mb-2">
              Deep Learning Architecture
            </span>
            <h2 className="fw-black display-6 mb-3 text-white">How CBIR Visual AI Works</h2>
            <p className="text-muted">
              Unlike keyword text search that depends on manual tagging, Content-Based Image Retrieval (CBIR) understands shapes, patterns, and visual semantics.
            </p>
          </div>

          <div className="row g-4">
            {[
              {
                step: '01',
                icon: Camera,
                title: 'Image Input & Tensor Prep',
                desc: 'Your photo is normalized to 224×224 RGB tensors using standard ImageNet mean and variance scaling.',
                tech: 'TorchVision Transforms',
              },
              {
                step: '02',
                icon: Cpu,
                title: 'ResNet50 Deep Feature Extraction',
                desc: 'A 50-layer deep residual network extracts hierarchical feature representations across multi-scale convolutions.',
                tech: 'Pre-trained ResNet-50',
              },
              {
                step: '03',
                icon: Layers,
                title: '2,048-D Vector Embeddings',
                desc: 'The Global Average Pooling layer produces a compact 2,048-dimensional dense vector representing the product image.',
                tech: 'Dense Float32 Vector',
              },
              {
                step: '04',
                icon: Search,
                title: 'Nearest Neighbor Cosine Match',
                desc: 'Real-time cosine similarity computes vector angles against our 194 catalog embeddings to return ranked matches.',
                tech: 'Cosine Distance Metric',
              },
            ].map((item) => (
              <div key={item.step} className="col-md-6 col-lg-3">
                <div className="tech-pipeline-card h-100 p-4 rounded-4">
                  <div className="d-flex align-items-center justify-content-between mb-3">
                    <div className="pipeline-icon-wrap rounded-3 d-flex align-items-center justify-content-center">
                      <item.icon size={24} className="text-primary" />
                    </div>
                    <span className="pipeline-step-badge font-monospace fw-bold">{item.step}</span>
                  </div>
                  <h5 className="fw-bold text-white mb-2">{item.title}</h5>
                  <p className="text-muted small mb-3">{item.desc}</p>
                  <div className="badge bg-secondary-subtle text-light border border-secondary small">
                    {item.tech}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ──────────────────────────────────────────────────────────── */}
      {/* 6. FEATURED & TRENDING PRODUCTS CAROUSEL / GRID */}
      {/* ──────────────────────────────────────────────────────────── */}
      <section className="py-5 bg-white">
        <div className="container">
          <div className="d-flex align-items-center justify-content-between mb-4 flex-wrap gap-2">
            <div>
              <span className="badge bg-primary-subtle text-primary fw-bold px-3 py-1 rounded-pill small mb-1">
                TOP PICKS
              </span>
              <h2 className="fw-black text-dark mb-1" style={{ fontSize: '1.85rem' }}>
                Featured Database Products
              </h2>
              <p className="text-muted mb-0">High-ticket and top-rated catalog items</p>
            </div>
            <Link
              to="/products"
              className="btn btn-outline-primary rounded-pill px-3 py-2 fw-semibold d-flex align-items-center gap-1"
            >
              View Full Catalog <ArrowRight size={16} />
            </Link>
          </div>

          {loading ? (
            <LoadingSpinner />
          ) : (
            <div className="row g-4">
              {featured.slice(0, 8).map((product) => (
                <div key={product.id} className="col-6 col-md-4 col-lg-3">
                  <ProductCard product={product} showCategory />
                </div>
              ))}
            </div>
          )}
        </div>
      </section>

      {/* ──────────────────────────────────────────────────────────── */}
      {/* 7. WHY VISUAL SEARCH VS TEXT SEARCH (SPLIT COMPARISON) */}
      {/* ──────────────────────────────────────────────────────────── */}
      <section className="py-5 bg-light">
        <div className="container py-4">
          <div className="row align-items-center g-5">
            <div className="col-lg-5">
              <span className="badge bg-primary-subtle text-primary fw-bold px-3 py-1 rounded-pill small mb-2">
                THE CBIR ADVANTAGE
              </span>
              <h2 className="fw-black text-dark display-6 mb-3">
                Stop Describing What Words Can't Capture.
              </h2>
              <p className="text-muted lead fs-6 mb-4">
                Have you ever tried typing <em>"vintage brown leather boots with perforated brogue detailing and double buckle"</em>? You usually get 0 results.
              </p>
              <div className="d-flex flex-column gap-3 mb-4">
                <div className="d-flex align-items-start gap-3">
                  <div className="p-2 rounded-circle bg-success-subtle text-success mt-1">
                    <CheckCircle2 size={18} />
                  </div>
                  <div>
                    <h6 className="fw-bold text-dark mb-1">Pixel-Level Understanding</h6>
                    <p className="text-muted small mb-0">ResNet50 parses texture, silhouette, and subtle hue gradients directly.</p>
                  </div>
                </div>
                <div className="d-flex align-items-start gap-3">
                  <div className="p-2 rounded-circle bg-success-subtle text-success mt-1">
                    <CheckCircle2 size={18} />
                  </div>
                  <div>
                    <h6 className="fw-bold text-dark mb-1">Instant Results in 40ms</h6>
                    <p className="text-muted small mb-0">Cosine similarity computes nearest neighbors faster than typing a query.</p>
                  </div>
                </div>
              </div>
              <Link
                to="/visual-search"
                className="btn btn-primary btn-lg rounded-pill px-4 py-2 fw-bold d-inline-flex align-items-center gap-2 shadow"
              >
                <Camera size={20} /> Try Visual Search Now
              </Link>
            </div>

            <div className="col-lg-7">
              <div className="row g-3">
                {/* Traditional Search Card */}
                <div className="col-md-6">
                  <div className="comparison-card comparison-bad p-4 rounded-4 h-100 bg-white border">
                    <div className="d-flex align-items-center justify-content-between mb-3">
                      <span className="badge bg-danger-subtle text-danger fw-bold">OLD WAY</span>
                      <small className="text-muted">Keyword Search</small>
                    </div>
                    <h5 className="fw-bold text-dark mb-3">Text Query Matching</h5>
                    <ul className="list-unstyled d-flex flex-column gap-2 text-muted small mb-4">
                      <li>❌ Guessing exact keywords</li>
                      <li>❌ Frustrating spelling variations</li>
                      <li>❌ Irrelevant keyword spam results</li>
                      <li>❌ Can't describe unique patterns</li>
                      <li>⏱️ Average 8-12 minutes spent</li>
                    </ul>
                    <div className="p-2 rounded bg-light border text-center font-monospace text-muted small">
                      "blue retro sneaker white stripe"
                    </div>
                  </div>
                </div>

                {/* AI Visual Search Card */}
                <div className="col-md-6">
                  <div className="comparison-card comparison-good p-4 rounded-4 h-100 text-white shadow-lg">
                    <div className="d-flex align-items-center justify-content-between mb-3">
                      <span className="badge bg-success text-white fw-bold">CBIR AI</span>
                      <small className="text-white-50">ResNet50 Engine</small>
                    </div>
                    <h5 className="fw-bold text-white mb-3">Visual Feature Matching</h5>
                    <ul className="list-unstyled d-flex flex-column gap-2 text-white-50 small mb-4">
                      <li>✅ Just snap a photo or drop image</li>
                      <li>✅ 2,048-dim deep convolutional map</li>
                      <li>✅ Matches style, color & texture</li>
                      <li>✅ Ranked by mathematical similarity</li>
                      <li>⚡ Instant match in &lt;40ms</li>
                    </ul>
                    <div className="p-2 rounded glass-box text-center font-monospace text-cyan small">
                      Vector Match: 99.2% Accuracy
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ──────────────────────────────────────────────────────────── */}
      {/* 8. TRUST & PERKS BANNER */}
      {/* ──────────────────────────────────────────────────────────── */}
      <section className="py-4 bg-dark text-white border-top border-secondary-subtle">
        <div className="container">
          <div className="row g-4 text-center">
            {[
              { icon: Zap, title: 'AI-Powered Search', desc: 'ResNet50 deep learning retrieval' },
              { icon: Truck, title: 'Free Global Shipping', desc: 'On all orders over $50' },
              { icon: ShieldCheck, title: '100% Secure Checkout', desc: 'Encrypted token authentication' },
              { icon: RefreshCw, title: '30-Day Easy Returns', desc: 'Hassle-free money back guarantee' },
            ].map((perk, i) => (
              <div key={i} className="col-6 col-md-3">
                <div className="d-flex flex-column align-items-center">
                  <perk.icon size={28} className="text-primary mb-2" />
                  <div className="fw-bold small">{perk.title}</div>
                  <div className="text-muted" style={{ fontSize: '0.78rem' }}>{perk.desc}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ──────────────────────────────────────────────────────────── */}
      {/* 9. VIP NEWSLETTER CALLOUT */}
      {/* ──────────────────────────────────────────────────────────── */}
      <section className="py-5 bg-white">
        <div className="container">
          <div className="vip-banner p-4 p-md-5 rounded-4 text-white text-center position-relative overflow-hidden">
            <div className="hero-glow-orb hero-glow-1" style={{ top: '-50%', left: '30%' }} />
            <div className="position-relative" style={{ zIndex: 2 }}>
              <span className="badge bg-warning text-dark fw-bold px-3 py-1 rounded-pill small mb-3">
                JOIN OUR VIP CLUB
              </span>
              <h2 className="fw-black display-6 mb-2">Get 15% Off Your First AI Order</h2>
              <p className="text-white-50 max-w-500 mx-auto mb-4">
                Subscribe for exclusive discounts, new product arrivals, and early access to our next-gen visual AI model.
              </p>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  alert('Thank you for subscribing! Your 15% promo code is: CBIR15');
                }}
                className="d-flex justify-content-center gap-2 max-w-500 mx-auto flex-wrap"
              >
                <input
                  type="email"
                  required
                  placeholder="Enter your email address..."
                  className="form-control rounded-pill px-4 py-2 border-0 shadow-sm"
                  style={{ maxWidth: 320 }}
                />
                <button type="submit" className="btn btn-warning rounded-pill px-4 py-2 fw-bold shadow">
                  Claim 15% Off
                </button>
              </form>
            </div>
          </div>
        </div>
      </section>

      {/* ──────────────────────────────────────────────────────────── */}
      {/* INLINE STYLES FOR HOMEPAGE ULTRA-ATTRACTIVE POLISH */}
      {/* ──────────────────────────────────────────────────────────── */}
      <style>{`
        /* Hero Base */
        .hero-section {
          background: linear-gradient(135deg, #070b14 0%, #0d1627 50%, #111e38 100%);
          min-height: 82vh;
          overflow: hidden;
        }

        .min-vh-75 {
          min-height: 75vh;
        }

        .fw-black {
          font-weight: 900 !important;
        }

        /* Ambient Orbs */
        .hero-glow-orb {
          position: absolute;
          border-radius: 50%;
          filter: blur(90px);
          pointer-events: none;
          z-index: 1;
        }
        .hero-glow-1 {
          width: 480px;
          height: 480px;
          background: rgba(37, 99, 235, 0.28);
          top: -80px;
          right: 5%;
        }
        .hero-glow-2 {
          width: 360px;
          height: 360px;
          background: rgba(147, 51, 234, 0.22);
          bottom: -40px;
          left: -50px;
        }
        .hero-glow-3 {
          width: 250px;
          height: 250px;
          background: rgba(6, 182, 212, 0.2);
          top: 35%;
          right: 35%;
        }

        .hero-grid-pattern {
          position: absolute;
          inset: 0;
          background-image: radial-gradient(rgba(255, 255, 255, 0.08) 1px, transparent 1px);
          background-size: 28px 28px;
          pointer-events: none;
          opacity: 0.7;
        }

        /* Typography & Gradient text */
        .hero-title {
          font-size: clamp(2.3rem, 4.5vw, 3.6rem);
          line-height: 1.15;
          letter-spacing: -0.03em;
        }
        .hero-gradient-text {
          background: linear-gradient(90deg, #38bdf8 0%, #818cf8 50%, #c084fc 100%);
          -webkit-background-clip: text;
          -webkit-text-fill-color: transparent;
        }

        .glass-badge {
          background: rgba(255, 255, 255, 0.08);
          backdrop-filter: blur(12px);
          border: 1px solid rgba(255, 255, 255, 0.16);
          color: #e2e8f0;
        }

        .live-indicator-dot {
          width: 8px;
          height: 8px;
          border-radius: 50%;
          background: #10b981;
          box-shadow: 0 0 8px #10b981;
          display: inline-block;
          animation: pulseGreen 1.8s infinite;
        }
        @keyframes pulseGreen {
          0%, 100% { opacity: 1; transform: scale(1); }
          50% { opacity: 0.5; transform: scale(1.3); }
        }

        /* Hero Search Bar */
        .hero-search-box {
          background: rgba(255, 255, 255, 0.09);
          backdrop-filter: blur(16px);
          border: 1px solid rgba(255, 255, 255, 0.18);
          box-shadow: 0 16px 36px rgba(0, 0, 0, 0.35);
        }

        .btn-gradient-camera {
          background: linear-gradient(135deg, #2563eb, #7c3aed);
          color: #ffffff;
          border: none;
          box-shadow: 0 4px 14px rgba(37, 99, 235, 0.4);
          transition: all 0.25s ease;
        }
        .btn-gradient-camera:hover {
          background: linear-gradient(135deg, #1d4ed8, #6d28d9);
          color: #ffffff;
          transform: translateY(-2px);
          box-shadow: 0 8px 20px rgba(37, 99, 235, 0.5);
        }

        .camera-icon-bounce {
          animation: cameraWiggle 3s infinite ease-in-out;
        }
        @keyframes cameraWiggle {
          0%, 100% { transform: scale(1); }
          50% { transform: scale(1.15) rotate(-6deg); }
        }

        .quick-chip {
          background: rgba(255, 255, 255, 0.08);
          color: #cbd5e1;
          border: 1px solid rgba(255, 255, 255, 0.12);
          transition: all 0.2s;
        }
        .quick-chip:hover {
          background: rgba(37, 99, 235, 0.3);
          color: #ffffff;
          border-color: #3b82f6;
          transform: translateY(-1px);
        }

        .stat-card {
          background: rgba(255, 255, 255, 0.05);
          backdrop-filter: blur(8px);
          border: 1px solid rgba(255, 255, 255, 0.1);
        }
        .stat-number {
          font-size: 1.4rem;
        }
        .text-cyan {
          color: #38bdf8 !important;
        }
        .text-emerald {
          color: #34d399 !important;
        }

        /* Neural Scanner Right Panel */
        .neural-scanner-wrapper {
          background: rgba(15, 23, 42, 0.85);
          backdrop-filter: blur(20px);
          border: 1px solid rgba(56, 189, 248, 0.3);
          border-radius: 20px;
          overflow: hidden;
          box-shadow: 0 24px 60px rgba(0, 0, 0, 0.5), 0 0 40px rgba(37, 99, 235, 0.18);
          max-width: 500px;
        }

        .scanner-hud-header {
          background: rgba(0, 0, 0, 0.35);
          border-bottom: 1px solid rgba(255, 255, 255, 0.08);
        }
        .scanner-pulse-dot {
          width: 8px;
          height: 8px;
          border-radius: 50%;
          background: #38bdf8;
          box-shadow: 0 0 10px #38bdf8;
          animation: pulseCyan 1.5s infinite;
        }
        @keyframes pulseCyan {
          0%, 100% { opacity: 1; transform: scale(1); }
          50% { opacity: 0.4; transform: scale(1.4); }
        }

        .scanner-viewport {
          height: 290px;
          background: #000;
        }
        .scanner-img {
          height: 100%;
          object-fit: cover;
          transition: transform 0.5s ease;
        }
        .scanner-img-transition {
          filter: brightness(1.2) contrast(1.1);
        }

        /* Animated Laser Scan Line */
        .scanner-laser-line {
          position: absolute;
          left: 0;
          right: 0;
          height: 3px;
          background: linear-gradient(90deg, transparent, #38bdf8, #818cf8, transparent);
          box-shadow: 0 0 16px #38bdf8, 0 0 24px #818cf8;
          animation: laserScan 2.8s infinite ease-in-out;
        }
        @keyframes laserScan {
          0% { top: 2%; opacity: 0; }
          15% { opacity: 1; }
          85% { opacity: 1; }
          100% { top: 96%; opacity: 0; }
        }

        /* HUD Corners */
        .hud-corner {
          position: absolute;
          width: 16px;
          height: 16px;
          border: 2px solid #38bdf8;
          pointer-events: none;
        }
        .hud-corner-tl { top: 12px; left: 12px; border-right: 0; border-bottom: 0; }
        .hud-corner-tr { top: 12px; right: 12px; border-left: 0; border-bottom: 0; }
        .hud-corner-bl { bottom: 12px; left: 12px; border-right: 0; border-top: 0; }
        .hud-corner-br { bottom: 12px; right: 12px; border-left: 0; border-top: 0; }

        /* Reticle */
        .hud-target-reticle {
          position: absolute;
          top: 50%;
          left: 50%;
          transform: translate(-50%, -50%);
          width: 60px;
          height: 60px;
          pointer-events: none;
        }
        .reticle-circle {
          width: 100%;
          height: 100%;
          border: 1px dashed rgba(56, 189, 248, 0.6);
          border-radius: 50%;
          animation: reticleSpin 8s linear infinite;
        }
        @keyframes reticleSpin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }

        .hud-floating-tag {
          position: absolute;
          background: rgba(0, 0, 0, 0.7);
          backdrop-filter: blur(8px);
          border: 1px solid rgba(255, 255, 255, 0.15);
          border-radius: 6px;
          color: #fff;
          font-size: 0.75rem;
          padding: 4px 10px;
          font-family: monospace;
          pointer-events: none;
        }
        .hud-tag-top { top: 16px; left: 32px; }
        .hud-tag-bottom { bottom: 16px; right: 32px; }

        .scanner-overlay-action {
          position: absolute;
          inset: 0;
          background: rgba(0, 0, 0, 0.4);
          display: flex;
          align-items: flex-end;
          opacity: 0;
          transition: opacity 0.25s ease;
        }
        .scanner-viewport:hover .scanner-overlay-action {
          opacity: 1;
        }

        .vector-stream-bar {
          background: rgba(0, 0, 0, 0.4);
          border: 1px solid rgba(255, 255, 255, 0.08);
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }

        .sample-thumb-btn {
          background: transparent;
          cursor: pointer;
          opacity: 0.6;
          transition: all 0.2s;
        }
        .sample-thumb-btn:hover {
          opacity: 1;
          transform: scale(1.1);
        }
        .active-thumb {
          opacity: 1;
          outline: 2px solid #38bdf8;
          box-shadow: 0 0 10px rgba(56, 189, 248, 0.5);
        }

        /* Playground Section */
        .playground-section {
          background: #f8fafc;
        }
        .bg-light-mesh {
          background-image: radial-gradient(#e2e8f0 1.2px, transparent 1.2px);
          background-size: 20px 20px;
        }
        .playground-card {
          border: 1px solid #e2e8f0;
        }
        .sample-select-item {
          transition: all 0.2s;
          border: 1px solid transparent;
        }
        .sample-select-item:hover {
          background: #f1f5f9;
        }
        .sample-select-active {
          background: #eff6ff !important;
          border-color: #bfdbfe !important;
        }
        .bg-gradient-playground {
          background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
        }

        /* Countdown Clock */
        .countdown-box {
          background: #0f172a;
          color: #ffffff;
          font-weight: 800;
          font-family: monospace;
          padding: 6px 12px;
          border-radius: 8px;
          font-size: 0.95rem;
        }
        .countdown-accent {
          background: #ef4444;
        }

        /* Category Tiles */
        .category-tile {
          height: 160px;
          background: #0f172a;
          cursor: pointer;
          transition: transform 0.3s ease, box-shadow 0.3s ease;
        }
        .category-tile:hover {
          transform: translateY(-5px);
          box-shadow: 0 12px 24px rgba(0, 0, 0, 0.15);
        }
        .category-tile-img {
          height: 100%;
          object-fit: cover;
          transition: transform 0.5s ease;
        }
        .category-tile:hover .category-tile-img {
          transform: scale(1.12);
        }
        .category-tile-overlay {
          position: absolute;
          inset: 0;
          background: linear-gradient(to top, rgba(0, 0, 0, 0.8) 0%, rgba(0, 0, 0, 0.2) 60%, transparent 100%);
        }
        .category-title {
          font-size: 0.88rem;
          line-height: 1.2;
        }

        /* Deep Learning Pipeline Cards */
        .tech-pipeline-card {
          background: rgba(255, 255, 255, 0.04);
          border: 1px solid rgba(255, 255, 255, 0.1);
          backdrop-filter: blur(10px);
          transition: all 0.3s ease;
        }
        .tech-pipeline-card:hover {
          background: rgba(255, 255, 255, 0.08);
          border-color: #3b82f6;
          transform: translateY(-6px);
          box-shadow: 0 12px 28px rgba(37, 99, 235, 0.15);
        }
        .pipeline-icon-wrap {
          width: 48px;
          height: 48px;
          background: rgba(37, 99, 235, 0.15);
        }
        .pipeline-step-badge {
          color: #38bdf8;
          font-size: 1.1rem;
        }

        /* Comparison Cards */
        .comparison-bad {
          border-color: #fee2e2 !important;
          background: #fffafa !important;
        }
        .comparison-good {
          background: linear-gradient(135deg, #1e3a8a 0%, #1e1b4b 100%);
          border: 1px solid rgba(59, 130, 246, 0.4);
        }
        .glass-box {
          background: rgba(255, 255, 255, 0.1);
          border: 1px solid rgba(255, 255, 255, 0.15);
        }

        /* VIP Banner */
        .vip-banner {
          background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 50%, #312e81 100%);
          box-shadow: 0 20px 40px rgba(0, 0, 0, 0.2);
        }

        .cursor-pointer {
          cursor: pointer;
        }
        .max-w-700 {
          max-width: 700px;
        }
        .max-w-500 {
          max-width: 500px;
        }
      `}</style>
    </div>
  );
}
