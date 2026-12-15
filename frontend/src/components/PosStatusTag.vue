<script setup lang="ts">
import Tag from 'openvue/tag'
import { computed } from 'vue'

import type { PosStatus } from '@/types/articles'
import { getPosStatusDisplay } from '@/utils/posStatus'

// Status of an article in one store: nothing when it is synced
const props = defineProps<{ status: PosStatus | undefined }>()

const display = computed(() => getPosStatusDisplay(props.status))
</script>

<template>
  <Tag
    v-if="display"
    :value="display.label"
    :severity="display.severity"
    :title="display.description"
  />
</template>
