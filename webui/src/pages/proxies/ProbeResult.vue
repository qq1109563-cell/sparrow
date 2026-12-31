<script setup lang="ts">
import { CircleCheck, CircleX } from '@lucide/vue'
import { bytes, targetLabel, type ProbeItem } from './meta'

defineProps<{ items: ProbeItem[] }>()
</script>

<template>
  <ul class="pr">
    <li v-for="(r, i) in items" :key="i" :class="r.ok ? 'ok' : 'fail'">
      <component :is="r.ok ? CircleCheck : CircleX" class="ic" />
      <div class="body">
        <p class="line">
          <b v-if="r.name" class="mono">{{ targetLabel(r.name) }}</b>
          <span v-if="r.ok" class="probe-meta">出口 IP <span class="mono">{{ r.ip || '未知' }}</span> <span class="latency-readout">延迟 <b>{{ r.latencyMilliseconds ?? '—' }}ms</b></span></span>
          <span v-else>连接失败</span>
        </p>
        <p v-if="r.ok && r.traffic.totalBytes" class="sub">测试流量 {{ bytes(r.traffic.totalBytes) }}</p>
        <p v-if="!r.ok && r.error" class="sub err" role="alert">{{ r.error.message === 'Proxy probe failed' ? '代理连接测试失败，请核对地址、密码和网络。' : r.error.message }}</p>
      </div>
    </li>
  </ul>
</template>

<style scoped>
.pr {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 2px;
}
li {
  display: flex;
  gap: 8px;
  padding: 8px 10px;
  border-radius: 14px;
  font-size: 12.5px;
}
li.ok {
  border: 1px solid color-mix(in srgb, var(--green) 18%, var(--hairline));
  background: linear-gradient(135deg, color-mix(in srgb, var(--green) 12%, var(--glass-bg)), color-mix(in srgb, var(--green) 5%, transparent));
  box-shadow: inset 0 1px 0 color-mix(in srgb, #fff 35%, transparent), 0 5px 16px -14px var(--green);
}
li.fail {
  border: 1px solid color-mix(in srgb, var(--red) 18%, var(--hairline));
  background: linear-gradient(135deg, color-mix(in srgb, var(--red) 12%, var(--glass-bg)), color-mix(in srgb, var(--red) 5%, transparent));
  box-shadow: inset 0 1px 0 color-mix(in srgb, #fff 25%, transparent), 0 5px 16px -14px var(--red);
}
.ic {
  width: 15px;
  height: 15px;
  flex-shrink: 0;
  margin-top: 2px;
}
.ok .ic {
  color: var(--green);
}
.fail .ic {
  color: var(--red);
}
.body {
  min-width: 0;
}
.line {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 8px;
}
.probe-meta {
  display: inline-flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
}
.latency-readout {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  min-height: 22px;
  padding: 0 8px;
  border: 0.5px solid color-mix(in srgb, var(--blue) 34%, var(--hairline));
  border-radius: 999px;
  color: var(--text-2);
  background: color-mix(in srgb, var(--blue) 8%, transparent);
}
.latency-readout b {
  color: var(--text);
  font-family: var(--font-mono);
  font-size: 10.5px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.sub {
  font-size: 11.5px;
  color: var(--text-3);
}
.sub.err {
  color: var(--red);
  word-break: break-word;
}
</style>
