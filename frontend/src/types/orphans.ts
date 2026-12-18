// An article of the POS of a store that no article of the dashboard is linked to:
// created by hand in the POS, only listed
export interface OrphanArticle {
  id: string
  store_id: string
  store_name: string
  pos_id: string
  name: string
  category: string
  price: number | null // null: no price in the POS
  stock_quantity: number | null
  barcode: string | null
  created_at: string
}
