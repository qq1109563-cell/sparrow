import type { CharacterThemeId } from '@/stores/ui'
import romeTrio from '@/assets/rome/trio.webp'
import romeThumb from '@/assets/rome/s_claude_h.webp'
import cyberHero from './cyber_hero.webp'
import cyberThumb from './cyber_thumb.webp'
import skylineHero from './skyline_hero.webp'
import skylineThumb from './skyline_thumb.webp'
import sakuraHero from './sakura_hero.webp'
import sakuraThumb from './sakura_thumb.webp'
import glassHero from './glass_hero.webp'
import glassThumb from './glass_thumb.webp'
import natureHero from './nature_hero.webp'
import natureThumb from './nature_thumb.webp'
import cosmosHero from './cosmos_hero.webp'
import cosmosThumb from './cosmos_thumb.webp'

export interface CharacterThemeArt {
  hero: string | null
  thumb: string | null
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
  minimal: {
    hero: null,
    thumb: null,
    framed: false,
    bannerFocus: 'center center',
  },
  glass: {
    hero: glassHero,
    thumb: glassThumb,
    framed: true,
    bannerFocus: 'center center',
  },
  nature: {
    hero: natureHero,
    thumb: natureThumb,
    framed: true,
    bannerFocus: 'center 42%',
  },
  cosmos: {
    hero: cosmosHero,
    thumb: cosmosThumb,
    framed: true,
    bannerFocus: 'center center',
  },
}
