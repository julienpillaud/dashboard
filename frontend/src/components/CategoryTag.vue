<script setup lang="ts">
import { Layers } from '@lucide/vue'
import Tag from 'openvue/tag'

// Category of an article, the same everywhere it is shown.
// Same shape as the color / taste tag, in a soft version of the primary color
// (follows the theme), with a lighter font so it stays discreet
defineProps<{ category: string }>()

const STYLE = { background: 'var(--p-primary-100)', color: 'var(--p-primary-700)' }
</script>

<template>
  <Tag :value="category" :style="STYLE" :pt="{ label: 'font-medium!' }">
    <template #icon>
      <Layers :size="12" class="shrink-0" />
    </template>
  </Tag>
</template>
