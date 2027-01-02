<script setup lang="ts">
import { computed, useId } from 'vue'

const fieldId = useId()
const labelId = `${fieldId}-label`
const hintId = `${fieldId}-hint`
const errId = `${fieldId}-error`

const props = withDefaults(defineProps<{ label?: string; hint?: string; error?: string; inline?: boolean; required?: boolean }>(), {
  inline: false,
})

const describedBy = computed(() => [props.hint ? hintId : '', props.error ? errId : ''].filter(Boolean).join(' ') || undefined)
</script>

<template>
  <div class="field" :class="{ inline }">
    <div v-if="label || hint" class="meta">
      <label v-if="label" :id="labelId" :for="fieldId" class="label">{{ label }}<span v-if="required" class="req" aria-hidden="true">*</span></label>
      <p v-if="hint && inline" :id="hintId" class="hint">{{ hint }}</p>
    </div>
    <div
      class="control"
      :id="fieldId"
      :aria-labelledby="label ? labelId : undefined"
      :aria-describedby="describedBy"
      :aria-errormessage="error ? errId : undefined"
      :aria-invalid="error ? 'true' : undefined"
      :aria-required="required ? 'true' : undefined"
      role="group"
    >
      <slot v-bind="{ id: fieldId, errorId: errId, 'aria-describedby': describedBy }" />
      <p v-if="hint && !inline" :id="hintId" class="hint">{{ hint }}</p>
      <p v-if="error" :id="errId" class="error" role="alert" aria-live="polite">{{ error }}</p>
    </div>
  </div>
</template>

<style scoped>
.field {
  display: flex;
  flex-direction: column;
  gap: 7px;
  min-width: 0;
}
.field.inline {
  flex-direction: row;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 10px 0;
  border-bottom: 1px solid var(--hairline);
}
.field.inline:last-child {
  border-bottom: 0;
}
.inline .meta {
  flex: 1;
  min-width: 0;
}
.inline .control {
  flex: 0 1 auto;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  min-width: 0;
}
.label {
  font-size: 13px;
  font-weight: 500;
  line-height: 1.4;
  letter-spacing: -0.005em;
  color: var(--text);
}
.inline .label {
  font-size: 13px;
  font-weight: 500;
}
.req {
  margin-left: 3px;
  color: var(--red);
}
.hint {
  margin-top: 4px;
  font-size: 12px;
  line-height: 1.45;
  color: var(--text-3);
}
.inline .hint {
  max-width: 48rem;
}
.error {
  display: flex;
  align-items: flex-start;
  gap: 5px;
  margin-top: 5px;
  font-size: 12px;
  line-height: 1.45;
  color: var(--text-red, var(--red));
}
.error::before {
  content: '';
  flex: 0 0 5px;
  width: 5px;
  height: 5px;
  margin-top: 0.48em;
  border-radius: 999px;
  background: var(--red);
}
@media (max-width: 560px) {
  .field.inline {
    flex-wrap: wrap;
    gap: 8px 14px;
  }
  .inline .meta {
    flex: 1 1 180px;
  }
  .inline .control {
    margin-left: auto;
    align-items: flex-end;
    max-width: 100%;
  }
}
</style>
