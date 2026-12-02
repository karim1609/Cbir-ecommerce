import React, { useEffect, useState, useCallback, useRef } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { SlidersHorizontal, Search, X, Camera } from 'lucide-react';
import type { Product, ProductFilters as ProductFiltersType, Category } from '../types';
import * as productService from '../services/productService';
import ProductGrid from '../components/products/ProductGrid';
import ProductFilters from '../components/products/ProductFilters';
import SortBar from '../components/products/SortBar';
import Pagination from '../components/products/Pagination';

const DEFAULT_PAGE_SIZE = 12;

const ProductsPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();

  const filtersFromURL = useCallback((): ProductFiltersType => ({
    page: parseInt(searchParams.get('page') || '1'),
    pageSize: DEFAULT_PAGE_SIZE,
    search: searchParams.get('search') || undefined,
    category: searchParams.get('category') || undefined,
    minPrice: searchParams.get('minPrice') ? parseFloat(searchParams.get('minPrice')!) : undefined,
    maxPrice: searchParams.get('maxPrice') ? parseFloat(searchParams.get('maxPrice')!) : undefined,
    rating: searchParams.get('rating') ? parseInt(searchParams.get('rating')!) : undefined,
    inStock: searchParams.get('inStock') === 'true' ? true : undefined,
    sortBy: (searchParams.get('sortBy') as ProductFiltersType['sortBy']) || 'newest',
  }), [searchParams]);

  const [filters, setFilters] = useState<ProductFiltersType>(filtersFromURL);
  const [searchInput, setSearchInput] = useState<string>(searchParams.get('search') || '');
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [totalCount, setTotalCount] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [categories, setCategories] = useState<Category[]>([]);
  const [mobileFiltersOpen, setMobileFiltersOpen] = useState(false);

  const debounceRef = useRef<number | null>(null);

  // Sync URL query params → state when navigating with query changes (e.g. from HomePage search)
  useEffect(() => {
    const nextFilters = filtersFromURL();
    setFilters(nextFilters);
    setSearchInput(nextFilters.search || '');
  }, [filtersFromURL]);

  // Sync filters → URL
  const syncURL = useCallback((f: ProductFiltersType) => {
    const params: Record<string, string> = {};
    if (f.page && f.page > 1) params.page = String(f.page);
    if (f.search?.trim()) params.search = f.search.trim();
    if (f.category) params.category = f.category;
    if (f.minPrice != null) params.minPrice = String(f.minPrice);
    if (f.maxPrice != null) params.maxPrice = String(f.maxPrice);
    if (f.rating != null) params.rating = String(f.rating);
    if (f.inStock) params.inStock = 'true';
    if (f.sortBy && f.sortBy !== 'newest') params.sortBy = f.sortBy;
    setSearchParams(params);
  }, [setSearchParams]);

  // Fetch products
  useEffect(() => {
    const fetchProducts = async () => {
      setLoading(true);
      setError(null);
      try {
        const response = await productService.getProducts(filters);
        setProducts(response.results);
        setTotalCount(response.count);
        setTotalPages(response.totalPages);
      } catch (err: any) {
        setError(err?.message || 'Failed to load products. Please try again.');
      } finally {
        setLoading(false);
      }
    };
    fetchProducts();
  }, [filters]);

  // Fetch categories once
  useEffect(() => {
    productService.getCategories().then(setCategories).catch(console.error);
  }, []);

  const applyTextSearch = useCallback((query: string) => {
    const trimmed = query.trim();
    const updated: ProductFiltersType = {
      ...filters,
      search: trimmed || undefined,
      page: 1,
      pageSize: DEFAULT_PAGE_SIZE,
    };
    setFilters(updated);
    syncURL(updated);
  }, [filters, syncURL]);

  const handleSearchInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const val = e.target.value;
    setSearchInput(val);

    if (debounceRef.current) {
      window.clearTimeout(debounceRef.current);
    }
    debounceRef.current = window.setTimeout(() => {
      applyTextSearch(val);
    }, 350);
  };

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (debounceRef.current) {
      window.clearTimeout(debounceRef.current);
    }
    applyTextSearch(searchInput);
  };

  const handleClearSearch = () => {
    if (debounceRef.current) {
      window.clearTimeout(debounceRef.current);
    }
    setSearchInput('');
    applyTextSearch('');
  };

  useEffect(() => {
    return () => {
      if (debounceRef.current) {
        window.clearTimeout(debounceRef.current);
      }
    };
  }, []);

  const handleFilterChange = (newFilters: ProductFiltersType) => {
    const updated = { ...newFilters, page: 1, pageSize: DEFAULT_PAGE_SIZE };
    setFilters(updated);
    setSearchInput(updated.search || '');
    syncURL(updated);
  };

  const handleSortChange = (sortBy: string) => {
    const updated = { ...filters, sortBy: sortBy as ProductFiltersType['sortBy'], page: 1 };
    setFilters(updated);
    syncURL(updated);
  };

  const handlePageChange = (page: number) => {
    const updated = { ...filters, page };
    setFilters(updated);
    syncURL(updated);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  return (
    <div className="container-xl py-4">
      {/* Page Header + Normal Text Search Bar */}
      <div className="d-flex flex-column flex-lg-row align-items-lg-center justify-content-between gap-3 mb-4">
        <div>
          <h1 className="fw-bold text-dark mb-1" style={{ fontSize: '1.9rem' }}>Shop All Products</h1>
          <p className="text-muted mb-0">
            {filters.search
              ? `Search results for "${filters.search}"`
              : 'Discover our full collection'}
          </p>
        </div>

        {/* Dedicated Text Search Form */}
        <form
          onSubmit={handleSearchSubmit}
          className="d-flex align-items-center gap-2 flex-grow-1"
          style={{ maxWidth: 560 }}
          role="search"
        >
          <div className="position-relative flex-grow-1">
            <Search
              size={18}
              className="position-absolute text-muted"
              style={{ top: '50%', left: 14, transform: 'translateY(-50%)', pointerEvents: 'none' }}
            />
            <input
              type="text"
              className="form-control ps-5 pe-5 py-2"
              placeholder="Search products by name, brand, or category..."
              aria-label="Search products by text"
              value={searchInput}
              onChange={handleSearchInputChange}
              style={{ borderRadius: 10, border: '1px solid #dee2e6', boxShadow: '0 1px 4px rgba(0,0,0,0.04)' }}
            />
            {searchInput && (
              <button
                type="button"
                aria-label="Clear search"
                className="btn btn-link p-0 position-absolute text-muted"
                onClick={handleClearSearch}
                style={{ top: '50%', right: 12, transform: 'translateY(-50%)' }}
              >
                <X size={16} />
              </button>
            )}
          </div>

          <button
            type="submit"
            className="btn btn-primary px-3 py-2 fw-semibold text-nowrap"
            style={{ borderRadius: 10 }}
          >
            Search
          </button>

          <Link
            to="/visual-search"
            className="btn btn-outline-primary px-3 py-2 d-flex align-items-center gap-1 text-nowrap"
            style={{ borderRadius: 10 }}
            title="Switch to Visual Image Search"
          >
            <Camera size={17} />
            <span className="d-none d-sm-inline">By Image</span>
          </Link>
        </form>
      </div>

      {/* Active Search Tag */}
      {filters.search && (
        <div className="d-flex align-items-center gap-2 mb-3 flex-wrap">
          <span className="small text-muted">Active query:</span>
          <span
            className="badge bg-primary-subtle text-primary d-inline-flex align-items-center gap-2 px-3 py-2 rounded-pill"
            style={{ fontSize: '0.84rem' }}
          >
            <span>&ldquo;{filters.search}&rdquo;</span>
            <button
              type="button"
              onClick={handleClearSearch}
              className="btn btn-link p-0 text-primary d-flex align-items-center"
              aria-label="Remove search filter"
            >
              <X size={14} />
            </button>
          </span>
        </div>
      )}

      <div className="row g-4">
        {/* Sidebar — desktop */}
        <div className="col-12 col-md-3 d-none d-md-block">
          <ProductFilters
            filters={filters}
            onFilterChange={handleFilterChange}
            categories={categories}
          />
        </div>

        {/* Main Content */}
        <div className="col-12 col-md-9">
          {/* Mobile filter toggle */}
          <div className="d-md-none mb-3">
            <button
              className="btn btn-outline-primary w-100 d-flex align-items-center justify-content-center gap-2"
              onClick={() => setMobileFiltersOpen(prev => !prev)}
              style={{ borderRadius: 10 }}
            >
              <SlidersHorizontal size={18} />
              <span>Filters & Sort</span>
            </button>

            {mobileFiltersOpen && (
              <div className="mt-2">
                <ProductFilters
                  filters={filters}
                  onFilterChange={f => { handleFilterChange(f); setMobileFiltersOpen(false); }}
                  categories={categories}
                />
              </div>
            )}
          </div>

          {/* Sort Bar */}
          <SortBar
            totalCount={totalCount}
            currentPage={filters.page || 1}
            pageSize={filters.pageSize || DEFAULT_PAGE_SIZE}
            sortBy={filters.sortBy || 'newest'}
            onSortChange={handleSortChange}
          />

          {/* Product Grid */}
          <ProductGrid
            products={products}
            loading={loading}
            error={error}
            showCategory
          />

          {/* Pagination */}
          {!loading && !error && (
            <Pagination
              currentPage={filters.page || 1}
              totalPages={totalPages}
              onPageChange={handlePageChange}
            />
          )}
        </div>
      </div>
    </div>
  );
};

export default ProductsPage;
