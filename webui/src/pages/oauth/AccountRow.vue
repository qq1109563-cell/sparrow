<script setup lang="ts">
import AccountCard from './AccountCard.vue'
import type { AccountSummary } from './meta'

defineProps<{ account: AccountSummary; selected?: boolean; dragging?: boolean; busy?: string; priority?: number; total?: number; priorityBusy?: boolean }>()
const emit = defineEmits<{ setPriority: [rank: number]; priorityEditing: [editing: boolean] }>()
</script>

<template>
  <AccountCard row :account="account" :selected="selected" :dragging="dragging" :busy="busy" :priority="priority" :total="total" :priority-busy="priorityBusy" @set-priority="emit('setPriority', $event)" @priority-editing="emit('priorityEditing', $event)" />
</template>
