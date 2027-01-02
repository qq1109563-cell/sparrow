import { ui } from '@/stores/ui'

function cssVar(name: string): string {
  if (typeof document === 'undefined') return ''
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim()
}

export interface ChartColors {
  primary?: string
  blue: string
  green: string
  orange: string
  red: string
  purple: string
  teal: string
  yellow: string
  pink: string
  indigo: string
  grid: string
  axis: string
  text: string
  text2: string
  tooltipBg: string
  tooltipBorder: string
  tooltipShadow?: string
  series: string[]
}

export function chartColors(): ChartColors {
  // Read after the theme attribute flips so both palettes stay in sync with CSS.
  void ui.dark
  void ui.palette
  const c = {
    primary: cssVar('--chart-primary') || cssVar('--accent') || '#2563eb',
    blue: cssVar('--blue') || '#2563eb',
    green: cssVar('--green') || '#16836f',
    orange: cssVar('--orange') || '#d97706',
    red: cssVar('--red') || '#dc2626',
    purple: cssVar('--purple') || '#6d4aff',
    teal: cssVar('--teal') || '#0d9488',
    yellow: cssVar('--yellow') || '#ca8a04',
    pink: cssVar('--pink') || '#d83d73',
    indigo: cssVar('--indigo') || '#4d65c8',
    // Hairlines track the active theme and remain legible on the snow white surface.
    grid: cssVar('--hairline') || cssVar('--chart-grid') || cssVar('--border') || 'rgba(148, 163, 184, 0.24)',
    axis: cssVar('--chart-axis') || cssVar('--text-3') || cssVar('--text-2') || '#64748b',
    text: cssVar('--text') || '#0f172a',
    text2: cssVar('--text-2') || '#475569',
    tooltipBg: cssVar('--tooltip-bg') || cssVar('--surface-solid') || 'transparent',
    // Prefer the theme's stronger border token so the floating panel stays defined.
    tooltipBorder: cssVar('--border-strong') || cssVar('--tooltip-border') || cssVar('--border') || cssVar('--hairline') || 'rgba(148, 163, 184, 0.35)',
    tooltipShadow: cssVar('--tooltip-shadow') || cssVar('--shadow-sm') || 'none',
  }
  const series = [c.primary || c.pink || c.blue, c.green, c.purple, c.orange, c.blue, c.pink, c.indigo, c.yellow]
    .filter((color): color is string => Boolean(color))
    .filter((color, index, colors) => colors.indexOf(color) === index)
  return { ...c, series }
}

export function tooltipBase(c: ChartColors) {
  return {
    backgroundColor: c.tooltipBg,
    borderColor: c.tooltipBorder,
    borderWidth: 1,
    confine: true,
    padding: [10, 12],
    textStyle: { color: c.text, fontSize: 12, fontFamily: '-apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC", sans-serif', fontWeight: 500 },
    extraCssText: [
      'border-radius:16px',
      `box-shadow:${c.tooltipShadow || 'none'},${cssVar('--card-highlight') || 'none'}`,
      'backdrop-filter:blur(24px) saturate(180%)',
      '-webkit-backdrop-filter:blur(24px) saturate(180%)',
      'font-variant-numeric:tabular-nums',
    ].join(';') + ';',
  }
}

export function axisBase(c: ChartColors) {
  return {
    axisLine: { show: false },
    axisTick: { show: false },
    axisLabel: { color: c.axis, fontSize: 10.5, fontFamily: 'SF Mono, SFMono-Regular, ui-monospace, Menlo, monospace', fontWeight: 500, fontVariantNumeric: 'tabular-nums' },
    splitLine: { lineStyle: { color: c.grid, type: 'dashed', width: 0.7, opacity: 0.72 } },
  }
}
