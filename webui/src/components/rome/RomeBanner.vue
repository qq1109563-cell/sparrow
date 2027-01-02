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
const visibleCrew = computed(() => {
  if (ui.width <= 767) return crew.slice(0, 4)
  if (ui.width <= 1100) return crew.slice(0, 8)
  return crew
})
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
      <h2 id="rome-banner-title" class="rb-title">{{ characterTheme.slogan }}</h2>
      <p v-if="subtitle" class="rb-sub">{{ subtitle }}</p>
    </div>
    <div v-if="isRomeCrew" class="rb-crew" aria-hidden="true">
      <img
        v-for="(src, idx) in visibleCrew"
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
  min-height: 100px;
  padding: 10px 22px 0;
  overflow: hidden;
  border-radius: 16px;
  border: 1px solid var(--border);
  box-shadow: var(--glass-specular), var(--shadow-sm);
  isolation: isolate;
}
.rome-banner::before {
  position: absolute;
  z-index: 0;
  pointer-events: none;
  content: '';
  inset: 0;
  background: linear-gradient(
    96deg,
    color-mix(in srgb, var(--accent-soft) 52%, transparent) 0%,
    color-mix(in srgb, var(--accent) 8%, transparent) 38%,
    transparent 74%
  );
}
.rb-copy {
  position: relative;
  z-index: 1;
  min-width: min(260px, 36%);
  flex: 0 1 330px;
  align-self: center;
  padding-bottom: 10px;
}
.rb-title {
  margin: 0;
  font-family: var(--font-display);
  font-size: clamp(22px, 2.2vw, 28px);
  font-weight: 700;
  line-height: 1.24;
  letter-spacing: -0.025em;
  color: var(--text);
  -webkit-text-stroke: 0;
  text-shadow: 0 2px 14px color-mix(in srgb, var(--accent-glow, var(--accent)) 35%, transparent);
}
.rb-sub {
  margin-top: 4px;
  font-size: 12.5px;
  color: var(--text-2);
}
.rb-crew {
  position: relative;
  z-index: 1;
  display: flex;
  flex: 1 1 min(600px, 58%);
  min-width: 0;
  max-width: min(600px, 62%);
  align-items: flex-end;
  justify-content: flex-end;
  padding-left: clamp(18px, 2.2vw, 30px);
  overflow: visible;
}
.rb-crew img {
  display: block;
  width: clamp(40px, 6.2vw, 84px);
  height: auto;
  max-width: 10.5%;
  margin-left: clamp(-28px, -2.1vw, -16px);
  flex: 0 1 10.5%;
  object-fit: contain;
  object-position: bottom center;
}
.rome-banner.has-character {
  padding-right: 0;
  align-items: stretch;
}
.rome-banner.is-minimal {
  min-height: 96px;
  padding: 16px 22px;
  align-items: center;
}
.rome-banner.is-minimal .rb-copy {
  flex: 1 1 auto;
  padding-bottom: 0;
}
.rb-character {
  position: relative;
  z-index: 1;
  flex: 0 1 min(360px, 44%);
  min-height: 100px;
  max-height: 108px;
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
:root[data-theme='dark']:not([data-character='cosmos']) .rb-character img {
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
    min-height: 96px;
    padding: 10px 20px 0;
  }
  .rome-banner.has-character {
    padding: 12px 16px 14px;
    gap: 10px;
  }
  .rb-character {
    width: 100%;
    flex: none;
    max-height: 120px;
    border-radius: 12px;
    border: 1px solid var(--border);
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
    width: clamp(38px, 7.6vw, 74px);
    max-width: 12.5%;
    margin-left: clamp(-28px, -3.8vw, -16px);
    flex-basis: 12.5%;
  }
}
@media (max-width: 767px) {
  .rome-banner {
    flex-direction: row;
    align-items: center;
    min-height: 74px;
    padding: 6px 14px 0;
    gap: 8px;
    border-radius: 16px;
  }
  .rome-banner.has-character {
    flex-direction: row;
    align-items: center;
    padding: 6px 10px 6px 14px;
    gap: 10px;
  }
  .rome-banner.has-character .rb-copy {
    padding-bottom: 0;
  }
  .rome-banner.has-character .rb-character {
    width: auto;
    flex: 0 0 clamp(104px, 36%, 144px);
    min-width: 0;
    height: 62px;
    min-height: 62px;
    max-height: 62px;
    border-radius: 10px;
    border: 1px solid var(--border);
  }
  .rb-copy {
    min-width: 0;
    flex: 1 1 auto;
    padding-bottom: 6px;
  }
  .rb-title {
    font-size: clamp(17px, 4.6vw, 21px);
  }
  .rb-sub {
    display: none;
  }
  .rb-crew {
    width: auto;
    max-width: 48%;
    flex-shrink: 0;
    padding-left: 10px;
  }
  .rb-crew img {
    margin-left: -12px;
    width: clamp(34px, 12vw, 48px);
    max-width: none;
    flex: 0 0 clamp(34px, 12vw, 48px);
  }
}
@media (prefers-reduced-motion: reduce) {
  .rome-bob {
    animation: none;
    transform: none;
  }
}
</style>
