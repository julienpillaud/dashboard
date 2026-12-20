export interface ArticleOrigin {
  name: string
  code: string | null
}

export interface ArticleVolume {
  value: number
  unit: string
}

export interface ArticleDeposit {
  unit: number
  crate: number | null
  packaging: number | null
}

// Possible color or taste, from the backend: code for the rendering, label as stored
export interface ArticleDetailOption {
  code: string
  label: string
}

export interface ArticleDetails {
  origin: ArticleOrigin | null
  color: string | null
  taste: string | null
  volume: ArticleVolume | null
  alcohol_by_volume: number | null
  deposit: ArticleDeposit | null
}

export type SyncStatus = 'synced' | 'out_of_sync' | 'not_created' | 'drifted' | 'deleted'

// A field changed by hand in the POS, with both values as text (null: empty in the
// POS, or a category or tax unknown to the app)
export type PosField = 'name' | 'price' | 'category' | 'tax'

export interface PosDifference {
  field: PosField
  app: string
  pos: string | null
}

export interface StorePosDifferences {
  store_id: string
  store_name: string
  differences: PosDifference[]
}

export interface PosArticle {
  price: number
  status: SyncStatus
}

export interface StoreArticle {
  pos: PosArticle
}

export interface Article {
  id: string
  name: string
  category: string
  total_cost: number
  tax_rate: number
  distributor: string | null
  details: ArticleDetails
  store_mapping: Record<string, StoreArticle>
  created_at: string
}
