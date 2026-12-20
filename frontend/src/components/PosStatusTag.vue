<script setup lang="ts">
import Tag from 'openvue/tag'
import { computed } from 'vue'

import type { SyncStatus } from '@/types/articles'
import { getPosStatusDisplay, type PosStatusKind } from '@/utils/posStatus'

// Status of an article in one store: nothing when it is synced
const props = defineProps<{ status: SyncStatus | undefined }>()

const display = computed(() => getPosStatusDisplay(props.status))

// A drift is pale red (the "danger" tag of openvue): it stands out.
// A failure is light grey with a red icon: the "secondary" tag, in slate
const SEVERITIES: Record<PosStatusKind, 'danger' | 'secondary'> = {
  drift: 'danger',
  failure: 'secondary',
}
const FAILURE_TOKENS = {
  colorScheme: { light: { secondary: { background: '{slate.100}', color: '{slate.700}' } } },
}
</script>

<template>
  <Tag
    v-if="display"
    :severity="SEVERITIES[display.kind]"
    :dt="display.kind === 'failure' ? FAILURE_TOKENS : undefined"
  >
    <i :class="['oi', display.icon, 'text-xs', { 'text-red-500': display.kind === 'failure' }]" />
    <span class="whitespace-nowrap">{{ display.label }}</span>
  </Tag>
</template>
