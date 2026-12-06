type ColorStyle = { background: string; color: string }

// Tag style by color code: the codes come from the backend (/articles/colors)
const COLOR_STYLES: Record<string, ColorStyle> = {
  // Bières
  BLANCHE: { background: '#efe3c8', color: '#7a6240' },
  BLONDE: { background: '#f3d97a', color: '#6e5304' },
  AMBREE: { background: '#eeb978', color: '#744511' },
  BRUNE: { background: '#c9ad96', color: '#4f3220' },
  FRUITEE: { background: '#d9c0e8', color: '#5f3478' },

  // Vins
  BLANC: { background: '#f1e9b5', color: '#756a1c' },
  ROSE: { background: '#f5b9c8', color: '#8c2c49' },
  ROUGE: { background: '#e0959c', color: '#6e1a25' },
}

const DEFAULT_COLOR_STYLE: ColorStyle = { background: '#d1d5db', color: '#374151' }

export const getColorStyle = (code: string | undefined): ColorStyle =>
  (code && COLOR_STYLES[code]) || DEFAULT_COLOR_STYLE
