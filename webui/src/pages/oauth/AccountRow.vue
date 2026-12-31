<script setup lang="ts">
import AccountCard from './AccountCard.vue'
import type { AccountSummary } from './meta'

defineProps<{ account: AccountSummary; selected?: boolean; dragging?: boolean; busy?: string }>()
</script>

<template>
  <AccountCard row :account="account" :selected="selected" :dragging="dragging" :busy="busy" />
</template>
