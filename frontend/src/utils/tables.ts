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
