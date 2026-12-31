<script setup lang="ts">
import { computed } from 'vue'
import { integer, pctValue, usd } from '@/utils/format'
import { cacheText, tokens, tps, type Usage } from './meta'

// Monthly usage lines for channel and API key pages:
// requests · success rate · failures, ↑ prompt · ↓ output · cache, TPS avg / peak / min, cost.
const props = withDefaults(defineProps<{ usage: Usage | null; dense?: boolean; showTps?: boolean }>(), { showTps: true })

const rate = computed(() => (props.usage?.successRate == null ? null : props.usage.successRate * 100))
</script>

<template>
  <dl class="sl" :class="{ dense }">
    <template v-if="usage && usage.total">
      <div class="r">
        <dt>请求</dt>
        <dd>
          <b class="num">{{ integer(usage.total) }}</b> 次
          <span class="sep">·</span>
          <span v-if="rate !== null" :class="rate < 80 ? (rate < 50 ? 'c-red' : 'c-orange') : 'c-green'">成功率 {{ pctValue(rate) }}</span>
          <template v-if="usage.error"><span class="sep">·</span><span class="c-red">失败 {{ integer(usage.error) }}</span></template>
        </dd>
      </div>
      <div class="r">
        <dt>Token</dt>
        <dd class="num">
          ↑ {{ tokens(usage.prompt) }} <span class="sep">·</span> ↓ {{ tokens(usage.output) }}
          <template v-if="usage.cacheRead"><span class="sep">·</span><span class="muted">缓存 {{ cacheText(usage.cacheRead, usage.cacheReadRatio, usage.prompt) }}</span></template>
        </dd>
      </div>
      <div v-if="showTps && usage.avgTps !== null" class="r">
        <dt>速度</dt>
        <dd class="num">
          平均 {{ tps(usage.avgTps) }}<template v-if="usage.maxTps !== null"><span class="sep">·</span>峰值 {{ tps(usage.maxTps) }}</template>
          ><template v-if="usage.minTps !== null"><span class="sep">·</span>最低 {{ tps(usage.minTps) }}</template>
        </dd>
      </div>
      <div class="r">
        <dt>金额</dt>
        <dd class="num"><b>{{ usd(usage.costTicks) }}</b></dd>
      </div>
    </template>
    <div v-else class="r">
      <dt>本月</dt>
      <dd class="faint"><slot name="empty">暂无调用</slot></dd>
    </div>
  </dl>
</template>

<style scoped>
.sl {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin: 0;
  font-size: 12.5px;
  min-width: 0;
}
.sl.dense {
  font-size: 12px;
  gap: 4px;
}
.r {
  display: grid;
  grid-template-columns: 40px minmax(0, 1fr);
  gap: 10px;
  min-height: 20px;
  padding-bottom: 4px;
  border-bottom: 0.5px solid color-mix(in srgb, var(--accent) 16%, var(--hairline));
  align-items: baseline;
}
.r:last-child {
  padding-bottom: 0;
  border-bottom: 0;
}
dt {
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.02em;
  color: var(--text-2);
}
dd {
  margin: 0;
  min-width: 0;
  overflow-wrap: anywhere;
  font-variant-numeric: tabular-nums;
  font-feature-settings: 'tnum' 1;
}
.sep {
  margin: 0 5px;
  color: color-mix(in srgb, var(--text-3) 72%, var(--accent) 28%);
}
b {
  font-weight: 600;
}
</style>
