<script setup lang="ts">
import { computed, ref, useAttrs } from 'vue'
import { Eye, EyeOff, X } from '@lucide/vue'

defineOptions({ inheritAttrs: false })

const props = defineProps<{
  modelValue: string | null | undefined
  placeholder?: string
  type?: 'text' | 'password' | 'url' | 'email'
  mono?: boolean
  disabled?: boolean
  invalid?: boolean
  clearable?: boolean
  autofocus?: boolean
  width?: string
}>()
const emit = defineEmits<{ 'update:modelValue': [value: string]; enter: [] }>()
const attrs = useAttrs()

const reveal = ref(false)
const inputType = computed(() => (props.type === 'password' && !reveal.value ? 'password' : props.type === 'password' ? 'text' : props.type || 'text'))
const inputAttrs = computed(() => {
  const { class: _cls, style: _st, ...rest } = attrs
  return rest
})

function onKeydown(e: KeyboardEvent): void {
  if (e.key === 'Enter' && !e.isComposing && e.keyCode !== 229) emit('enter')
}
</script>

<template>
  <div class="ctl wrap" :class="[$attrs.class, { mono, disabled, invalid }]" :style="[($attrs.style as any), { width }]">
    <input
      v-bind="inputAttrs"
      :value="modelValue ?? ''"
      :type="inputType"
      :placeholder="placeholder"
      :disabled="disabled"
      :autofocus="autofocus"
      :aria-invalid="invalid || undefined"
      spellcheck="false"
      :autocomplete="typeof attrs.autocomplete === 'string' ? attrs.autocomplete : 'off'"
      @input="emit('update:modelValue', ($event.target as HTMLInputElement).value)"
      @keydown="onKeydown"
    />
    <button v-if="!disabled && clearable && modelValue" type="button" class="icon" aria-label="清除" @click="emit('update:modelValue', '')"><X /></button>
    <button v-if="!disabled && type === 'password'" type="button" class="icon" :aria-label="reveal ? '隐藏' : '显示'" @click="reveal = !reveal">
      <EyeOff v-if="reveal" /><Eye v-else />
    </button>
  </div>
</template>

<style scoped>
.wrap {
  display: flex;
  align-items: center;
  gap: 6px;
  padding-right: 6px;
  cursor: text;
}
.wrap.disabled {
  cursor: not-allowed;
}
input {
  flex: 1;
  min-width: 0;
  height: 100%;
  border: 0;
  outline: 0;
  background: none;
  font: inherit;
  color: inherit;
}
input::placeholder {
  color: color-mix(in srgb, var(--text-3) 86%, var(--text-2));
  opacity: 1;
}
:root[data-theme='dark'] input::placeholder {
  color: color-mix(in srgb, var(--text-3) 90%, var(--text-2));
  opacity: 1;
}
.icon {
  display: grid;
  place-items: center;
  flex: 0 0 24px;
  width: 24px;
  height: 24px;
  border-radius: 6px;
  color: var(--text-3);
  transition: color 0.15s var(--ease-out), background 0.15s var(--ease-out);
}
.icon:hover {
  color: var(--text);
  background: var(--fill-2);
}
.icon svg {
  width: 13px;
  height: 13px;
}
@media (max-width: 767px) {
  input {
    font-size: 16px;
    -webkit-text-size-adjust: 100%;
  }
}
</style>
