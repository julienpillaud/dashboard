import type { Article } from '@/types/articles'
import type { Category } from '@/types/categories'
import type { Store } from '@/types/stores'
import type { Tax } from '@/types/taxes'

export const STORE: Store = {
  id: '0193f5a0-7c3e-7b1a-9d2e-4f5a6b7c8d01',
  name: 'Cave',
  slug: 'cave',
}

export const WINE: Category = {
  id: '0193f5a0-7c3e-7b1a-9d2e-4f5a6b7c8d02',
  name: 'Vin',
  fields: {
    origin: true,
    color: true,
    taste: false,
    volume: true,
    alcohol_by_volume: true,
    deposit_unit: true,
    deposit_crate: true,
    deposit_packaging: true,
  },
}

export const BEER: Category = {
  id: '0193f5a0-7c3e-7b1a-9d2e-4f5a6b7c8d05',
  name: 'Bière',
  fields: {
    origin: false,
    color: false,
    taste: false,
    volume: true,
    alcohol_by_volume: true,
    deposit_unit: true,
    deposit_crate: false,
    deposit_packaging: false,
  },
}

export const TAX: Tax = { id: '0193f5a0-7c3e-7b1a-9d2e-4f5a6b7c8d03', rate: 20 }

export const BURGUNDY = { name: 'Bourgogne', code: 'FR' }

export const ARTICLE: Article = {
  id: '0193f5a0-7c3e-7b1a-9d2e-4f5a6b7c8d04',
  name: 'Pinot noir',
  category: 'Vin',
  total_cost: 6.2,
  tax_rate: 20,
  distributor: 'Domaine',
  details: {
    origin: BURGUNDY,
    color: 'Rouge',
    taste: null,
    volume: { value: 75, unit: 'cL' },
    alcohol_by_volume: 13.5,
    deposit: { unit: 0.2, crate: 3, packaging: 6 },
  },
  store_mapping: {
    [STORE.id]: { store_name: 'Cave', price: 14.9, status: 'synced' },
  },
  created_at: '2026-12-01T10:00:00Z',
}

export const GET_RESPONSES: Record<string, unknown> = {
  '/stores': [STORE],
  '/categories': [WINE, BEER],
  '/taxes': [TAX],
  '/origins': [BURGUNDY],
  '/articles/colors': [{ code: 'red', label: 'Rouge' }],
  '/articles/tastes': [],
}

export const RECOMMENDED_PRICE = 14
