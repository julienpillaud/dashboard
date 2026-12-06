<script setup lang="ts">
import '@/assets/labels/fonts.css'
import LargeLabel from '@/components/labels/LargeLabel.vue'
import SmallLabel from '@/components/labels/SmallLabel.vue'
import type { LabelSheet } from '@/types/labels'

defineProps<{ sheet: LabelSheet }>()
</script>

<template>
  <!-- One A4 landscape page -->
  <div class="sheet" :class="`sheet--${sheet.label_format}`">
    <template v-for="(label, index) in sheet.labels" :key="index">
      <SmallLabel v-if="sheet.label_format === 'small'" :label="label" />
      <LargeLabel v-else :label="label" />
    </template>
  </div>
</template>

<style scoped>
/* Same positions as the previous version: 5 mm margin, then a fixed grid in mm */
.sheet {
  width: 297mm;
  height: 210mm;
  padding: 5mm 0 0 5mm;
  display: grid;
  align-content: start;
  background: white;
  /* Nothing may go past the page, or the printer would add a blank page */
  overflow: hidden;
}

.sheet--small {
  grid-template-columns: repeat(4, 71.75mm);
  grid-auto-rows: 20mm;
}

.sheet--large {
  grid-template-columns: repeat(3, 95.67mm);
  grid-auto-rows: 66.67mm;
}
</style>
