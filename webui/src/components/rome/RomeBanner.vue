<script setup lang="ts">
import { computed } from 'vue'
import { currentCharacterThemeOption, ui } from '@/stores/ui'
import { CHARACTER_THEME_ART } from '@/assets/characters'
import claude from '@/assets/rome/s_claude.webp'
import gpt from '@/assets/rome/s_gpt.webp'
import ds from '@/assets/rome/s_ds.webp'
import qwen from '@/assets/rome/s_qwen.webp'
import kimi from '@/assets/rome/s_kimi.webp'
import minimax from '@/assets/rome/s_minimax.webp'
import gemini from '@/assets/rome/s_gemini.webp'
import grok from '@/assets/rome/s_grok.webp'
import glm from '@/assets/rome/s_glm.webp'
import doubao from '@/assets/rome/s_doubao.webp'

withDefaults(
  defineProps<{
    subtitle?: string
  }>(),
  { subtitle: 'Sparrow 模型网关 · 实时调度运行中' },
)

const crew = [claude, gpt, ds, qwen, kimi, minimax, gemini, grok, glm, doubao]
const characterTheme = computed(() => currentCharacterThemeOption())
const characterArt = computed(() => CHARACTER_THEME_ART[ui.character] ?? CHARACTER_THEME_ART.rome)
const isRomeCrew = computed(() => ui.character === 'rome')
const isMinimal = computed(() => !characterArt.value.hero)
</script>

<template>
  <section
    class="rome-banner rome-glass"
    :class="{ 'has-character': !isRomeCrew && !isMinimal, 'is-minimal': isMinimal }"
    aria-labelledby="rome-banner-title"
  >
    <div class="rb-copy">
      <h2 id="rome-banner-title" class="rome-title rb-title">{{ characterTheme.slogan }}</h2>
      <p v-if="subtitle" class="rb-sub">{{ subtitle }}</p>
    </div>
    <div v-if="isRomeCrew" class="rb-crew" aria-hidden="true">
      <img
        v-for="(src, idx) in crew"
        :key="idx"
        :src="src"
        alt=""
        class="rome-bob"
        decoding="async"
        :style="{ animationDelay: `${-idx * 1.1}s` }"
      />
    </div>
    <div v-else-if="characterArt.hero" class="rb-character" aria-hidden="true">
      <Transition name="char-fade" mode="out-in">
        <img
          :key="ui.character"
          :src="characterArt.hero"
          alt=""
          width="1024"
          height="768"
          decoding="async"
          :style="{ objectPosition: characterArt.bannerFocus }"
        />
      </Transition>
    </div>
  </section>
</template>

<style scoped>
.rome-banner {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 12px clamp(16px, 2.5vw, 32px);
  min-height: 108px;
  padding: 10px 24px 0;
  overflow: hidden;
  border-radius: 26px;
  isolation: isolate;
}
.rome-banner::before,
.rome-banner::after {
  position: absolute;
  z-index: 0;
  pointer-events: none;
  content: '';
  inset: 0;
}
.rome-banner::before {
  background:
    linear-gradient(112deg, color-mix(in srgb, var(--accent) 15%, transparent), transparent 48%),
    var(--banner-overlay, linear-gradient(112deg, transparent 48%, color-mix(in srgb, var(--surface-solid) 10%, transparent)));
}
.rome-banner::after {
  background: linear-gradient(90deg, transparent 48%, color-mix(in srgb, var(--rome-glass-highlight) 38%, transparent));
  opacity: 0.7;
}
.rb-copy {
  position: relative;
  z-index: 1;
  min-width: min(270px, 36%);
  flex: 0 1 330px;
  align-self: center;
  padding-bottom: 10px;
}
.rb-title {
  margin: 0;
  font-size: clamp(25px, 2.5vw, 34px);
  line-height: 1.2;
}
.rb-sub {
  margin-top: 6px;
  font-size: 13px;
  color: var(--text-2);
}
.rb-crew {
  position: relative;
  z-index: 1;
  display: flex;
  flex: 1 1 min(620px, 58%);
  min-width: 0;
  max-width: min(620px, 62%);
  align-items: flex-end;
  justify-content: flex-end;
  padding-left: clamp(18px, 2.2vw, 30px);
  overflow: visible;
}
.rb-crew img {
  display: block;
  width: clamp(42px, 6.8vw, 92px);
  height: auto;
  max-width: 10.5%;
  margin-left: clamp(-30px, -2.2vw, -18px);
  flex: 0 1 10.5%;
  object-fit: contain;
  object-position: bottom center;
}
.rome-banner.has-character {
  padding-right: 0;
  align-items: stretch;
}
.rome-banner.is-minimal {
  min-height: 88px;
  padding: 16px 24px;
  align-items: center;
}
.rome-banner.is-minimal .rb-copy {
  flex: 1 1 auto;
  padding-bottom: 0;
}
.rb-character {
  position: relative;
  z-index: 1;
  flex: 0 1 min(380px, 46%);
  min-height: 124px;
  max-height: 148px;
  overflow: hidden;
  display: flex;
  justify-content: flex-end;
}
.rb-character img {
  width: 100%;
  height: 100%;
  display: block;
  object-fit: cover;
  mask-image: linear-gradient(90deg, transparent 0%, #000 22%);
  -webkit-mask-image: linear-gradient(90deg, transparent 0%, #000 22%);
  transition: filter 0.2s ease;
}
:global(:root[data-theme='dark']:not([data-character='cosmos'])) .rb-character img {
  filter: brightness(0.86) contrast(1.04) saturate(0.94);
}
.char-fade-enter-active,
.char-fade-leave-active {
  transition: opacity 0.22s ease;
}
.char-fade-enter-from,
.char-fade-leave-to {
  opacity: 0;
}
@media (max-width: 1100px) {
  .rome-banner {
    flex-direction: column;
    align-items: flex-start;
    min-height: 104px;
    padding: 10px 20px 0;
  }
  .rome-banner.has-character {
    padding: 12px 16px 14px;
    gap: 10px;
  }
  .rb-character {
    width: 100%;
    flex: none;
    max-height: 136px;
    border-radius: 16px;
    border: 1px solid var(--rome-glass-border);
  }
  .rb-character img {
    mask-image: none;
    -webkit-mask-image: none;
  }
  .rb-copy {
    padding-bottom: 0;
  }
  .rb-crew {
    width: 100%;
    max-width: 100%;
    align-self: center;
    justify-content: center;
    padding-left: clamp(18px, 4vw, 30px);
  }
  .rb-crew img {
    width: clamp(40px, 8vw, 78px);
    max-width: 12.5%;
    margin-left: clamp(-30px, -4vw, -18px);
    flex-basis: 12.5%;
  }
}
@media (max-width: 767px) {
  .rome-banner {
    flex-direction: row;
    align-items: center;
    min-height: 78px;
    padding: 8px 14px 0;
    gap: 6px;
    border-radius: 22px;
  }
  .rome-banner.has-character {
    flex-direction: row;
    align-items: center;
    padding: 8px 10px 8px 14px;
    gap: 10px;
  }
  .rome-banner.has-character .rb-copy {
    padding-bottom: 0;
  }
  .rome-banner.has-character .rb-character {
    width: auto;
    flex: 0 0 clamp(108px, 38%, 152px);
    min-width: 0;
    height: 82px;
    min-height: 82px;
    max-height: 82px;
    border-radius: 14px;
    border: 1px solid var(--rome-glass-border);
  }
  .rb-copy {
    min-width: 0;
    flex: 1 1 auto;
    padding-bottom: 8px;
  }
  .rb-title {
    font-size: clamp(19px, 5vw, 24px);
    -webkit-text-stroke-width: 5px;
  }
  .rb-sub {
    display: none;
  }
  .rb-crew {
    width: auto;
    max-width: 50%;
    flex-shrink: 0;
    padding-left: 12px;
  }
  .rb-crew img {
    margin-left: -13px;
    width: clamp(36px, 13vw, 52px);
    max-width: none;
    flex: 0 0 clamp(36px, 13vw, 52px);
  }
  .rb-crew img:nth-child(n + 5) {
    display: none;
  }
}
@media (min-width: 768px) and (max-width: 1100px) {
  .rb-crew img:nth-child(n + 9) {
    display: none;
  }
}
@media (prefers-reduced-motion: reduce) {
  .rome-bob {
    animation: none;
    transform: none;
  }
}
</style>
