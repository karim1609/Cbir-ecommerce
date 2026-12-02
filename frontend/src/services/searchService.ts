import axios from 'axios';
import apiClient from './api';
import type { SearchResponse, Product, PaginatedResponse, SearchResult } from '../types';
import { mockProducts } from '../utils/mockData';

interface BackendSearchHit {
  rank: number;
  product_id: number;
  name: string;
  slug: string;
  price: string | number;
  image: string;
  image_url: string;
  similarity: number;
  similarity_score: number;
  product?: Product;
}

interface BackendImageSearchResponse {
  model: string;
  embedding_dim: number;
  search_time: number;
  count: number;
  query_image: {
    filename: string;
    format: string;
    width: number;
    height: number;
    size_bytes: number;
  };
  results: BackendSearchHit[];
}

export async function searchByImage(imageFile: File, limit = 5): Promise<SearchResponse> {
  const formData = new FormData();
  formData.append('image', imageFile);
  formData.append('limit', String(limit));

  try {
    const response = await apiClient.post<BackendImageSearchResponse>(
      '/search/image/',
      formData,
      {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
        timeout: 60000,
      },
    );

    const data = response.data;
    const mappedResults: SearchResult[] = (data.results ?? []).map((hit, index) => {
      const product: Product = hit.product ?? {
        id: hit.product_id,
        name: hit.name,
        slug: hit.slug,
        description: '',
        price: Number(hit.price),
        category: { id: 0, name: 'Catalog', slug: 'catalog', description: '', image: hit.image_url, productCount: 0 },
        images: [{ id: hit.product_id, url: hit.image_url || hit.image, alt: hit.name, isPrimary: true }],
        rating: 4.5,
        reviewCount: 0,
        inStock: true,
        stockCount: 1,
        tags: [],
        brand: '',
        isFeatured: false,
        isTrending: false,
        createdAt: new Date().toISOString(),
      };

      return {
        product,
        similarityScore: Number(hit.similarity_score ?? hit.similarity ?? 0),
        rank: hit.rank ?? index + 1,
      };
    });

    return {
      queryImage: URL.createObjectURL(imageFile),
      results: mappedResults,
      totalFound: data.count ?? mappedResults.length,
      searchTime: data.search_time ?? 0,
    };
  } catch (err) {
    if (axios.isAxiosError(err)) {
      const respData = err.response?.data as Record<string, unknown> | undefined;
      const detail =
        (typeof respData?.detail === 'string' && respData.detail) ||
        (Array.isArray(respData?.image) && String(respData.image[0])) ||
        err.message;
      throw new Error(detail || 'Visual search request failed.');
    }
    throw err instanceof Error ? err : new Error('Visual search request failed.');
  }
}

export async function searchByText(query: string): Promise<Product[]> {
  try {
    const response = await apiClient.get<PaginatedResponse<Product>>('/products/', {
      params: { search: query, pageSize: 20 },
    });
    return response.data.results;
  } catch {
    const q = query.toLowerCase();
    return mockProducts.filter(
      (p) =>
        p.name.toLowerCase().includes(q) ||
        p.brand.toLowerCase().includes(q) ||
        p.tags.some((t) => t.toLowerCase().includes(q)),
    );
  }
}
