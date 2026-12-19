// Passthrough for DataTable columns of numbers: aligned right (header too),
// with fixed-width digits so they line up in column.
// "text-right!": the theme already sets the alignment of the cells and would win otherwise
export const NUMBER_COLUMN = {
  columnHeaderContent: 'justify-end',
  bodyCell: 'text-right! tabular-nums',
}

// Light grey header row, for a table inside a white card (inventories, anomalies)
export const CARD_TABLE_TOKENS = {
  headerCell: { background: '{slate.50}' },
}

// Paginator: on mobile (below md) only "‹ 3 / 12 ›", the full one from md.
// A new object each time: the Paginator replaces the strings of the object it gets
// with arrays, so a shared object crashes the next table that uses it (blank page).
export function paginatorTemplate() {
  return {
    '767px': 'PrevPageLink CurrentPageReport NextPageLink',
    default: 'FirstPageLink PrevPageLink PageLinks NextPageLink LastPageLink RowsPerPageDropdown',
  }
}
export const PAGINATOR_REPORT = '{currentPage} / {totalPages}'
