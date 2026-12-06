import ambree from '@/assets/labels/backgrounds/ambree.jpg'
import blanc from '@/assets/labels/backgrounds/blanc.jpg'
import blanche from '@/assets/labels/backgrounds/blanche.jpg'
import blonde from '@/assets/labels/backgrounds/blonde.jpg'
import brune from '@/assets/labels/backgrounds/brune.jpg'
import defaultBackground from '@/assets/labels/backgrounds/default.jpg'
import fruitee from '@/assets/labels/backgrounds/fruitee.jpg'
import rose from '@/assets/labels/backgrounds/rose.jpg'
import rouge from '@/assets/labels/backgrounds/rouge.jpg'
import type { LabelBatch, LabelFormat, LabelSheet } from '@/types/labels'

// =============================================================================
// Rendering by code: the codes come from the backend (/articles/colors, /articles/tastes)

// Large labels: background image by color code
const BACKGROUNDS: Record<string, string> = {
  AMBREE: ambree,
  BLANC: blanc,
  BLANCHE: blanche,
  BLONDE: blonde,
  BRUNE: brune,
  FRUITEE: fruitee,
  ROSE: rose,
  ROUGE: rouge,
}

// True when the color has its own image (default.jpg is used otherwise)
export const hasColorBackground = (code: string | undefined): code is string =>
  !!code && code in BACKGROUNDS

export const getBackgroundUrl = (code: string | undefined) =>
  hasColorBackground(code) ? BACKGROUNDS[code] : defaultBackground

type TasteStyle = { background: string; color: string }

// Small labels: colors by taste code
const TASTE_STYLES: Record<string, TasteStyle> = {
  IODE: { background: 'rgb(0, 84, 147)', color: 'white' },
  VEGETAL: { background: 'rgb(0, 84, 147)', color: 'white' },
  TOURBE: { background: 'rgb(148, 82, 0)', color: 'white' },
  TOASTE: { background: 'rgb(148, 82, 0)', color: 'white' },
  FLORAL: { background: 'rgb(115, 250, 121)', color: 'white' },
  BOISE: { background: 'rgb(0, 144, 81)', color: 'white' },
  EPICE: { background: 'rgb(255, 147, 0)', color: 'white' },
  FRUITE: { background: 'rgb(148, 17, 0)', color: 'white' },
}

const DEFAULT_TASTE_STYLE: TasteStyle = {
  background: 'rgb(240, 240, 240)',
  color: 'rgb(80, 80, 80)',
}

export const getTasteStyle = (code: string | undefined): TasteStyle =>
  (code && TASTE_STYLES[code]) || DEFAULT_TASTE_STYLE

// =============================================================================
// Name
// Font size by name length: the browser wraps the lines, long names get smaller
export const getNameSize = (name: string, sizes: { maxLength: number; size: number }[]) =>
  `${(sizes.find((step) => name.length <= step.maxLength) ?? sizes.at(-1)!).size}px`

export const getFlagUrl = (code: string) => `https://flagcdn.com/w160/${code.toLowerCase()}.png`

// =============================================================================
// Sheets
// Temporary: should come from the backend
export const LABEL_FORMAT_NAMES: Record<LabelFormat, string> = { small: 'Petit', large: 'Grand' }

// A sheet with its place: number in the whole batch (used in the print URL)
// and position among the sheets of its format (the "2" of "2/3")
export interface NumberedSheet {
  sheet: LabelSheet
  number: number
  position: number
}

export interface SheetGroup {
  format: LabelFormat
  sheets: NumberedSheet[]
}

// Sheets grouped by format, in the order they come from the backend
export const groupSheets = (batch: LabelBatch): SheetGroup[] => {
  const groups: SheetGroup[] = []
  batch.sheets.forEach((sheet, index) => {
    let group = groups.find((other) => other.format === sheet.label_format)
    if (!group) {
      group = { format: sheet.label_format, sheets: [] }
      groups.push(group)
    }
    group.sheets.push({ sheet, number: index + 1, position: group.sheets.length + 1 })
  })
  return groups
}
