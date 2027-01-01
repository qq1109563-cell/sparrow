import type { CharacterThemeId } from '@/stores/ui'
import romeTrio from '@/assets/rome/trio.webp'
import romeThumb from '@/assets/rome/s_claude_h.webp'
import cyberHero from './cyber_hero.webp'
import cyberThumb from './cyber_thumb.webp'
import skylineHero from './skyline_hero.webp'
import skylineThumb from './skyline_thumb.webp'
import sakuraHero from './sakura_hero.webp'
import sakuraThumb from './sakura_thumb.webp'

export interface CharacterThemeArt {
  hero: string
  thumb: string
  framed: boolean
  bannerFocus: string
}

export const CHARACTER_THEME_ART: Record<CharacterThemeId, CharacterThemeArt> = {
  rome: {
    hero: romeTrio,
    thumb: romeThumb,
    framed: false,
    bannerFocus: 'center bottom',
  },
  cyber: {
    hero: cyberHero,
    thumb: cyberThumb,
    framed: true,
    bannerFocus: 'center 14%',
  },
  skyline: {
    hero: skylineHero,
    thumb: skylineThumb,
    framed: true,
    bannerFocus: 'center 18%',
  },
  sakura: {
    hero: sakuraHero,
    thumb: sakuraThumb,
    framed: true,
    bannerFocus: 'center 12%',
  },
}
