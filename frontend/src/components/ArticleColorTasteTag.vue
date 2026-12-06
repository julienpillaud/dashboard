<script setup lang="ts">
import { Droplet, Leaf } from '@lucide/vue'
import Tag from 'openvue/tag'
import { computed } from 'vue'

import { useArticleDetailOptions } from '@/composables/useArticleDetailOptions'
import type { ArticleDetails } from '@/types/articles'
import { getColorStyle, getTasteStyle } from '@/utils/colors'

// A category uses either the color (beers, wines) or the taste (spirits), never both:
// one tag for the "Couleur / Saveur" columns, the color first if an article had both.
// A small icon tells them apart: a droplet for the color, a leaf for the taste
// (Lucide icons: openicons has none for them)
const props = defineProps<{ details: ArticleDetails }>()
const { getColorCode, getTasteCode } = useArticleDetailOptions()

const tag = computed(() => {
  const { color, taste } = props.details
  if (color) return { value: color, icon: Droplet, style: getColorStyle(getColorCode(color)) }
  if (taste) return { value: taste, icon: Leaf, style: getTasteStyle(getTasteCode(taste)) }
  return undefined
})
</script>

<template>
  <Tag v-if="tag" :value="tag.value" :style="tag.style">
    <template #icon>
      <component :is="tag.icon" :size="12" class="shrink-0" />
    </template>
  </Tag>
</template>
