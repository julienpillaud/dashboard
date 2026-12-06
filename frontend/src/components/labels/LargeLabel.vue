<script setup lang="ts">
import { computed } from 'vue'

import { useArticleDetailOptions } from '@/composables/useArticleDetailOptions'
import type { Label } from '@/types/labels'
import { formatCurrency, formatVolume } from '@/utils/format'
import { getBackgroundUrl, getNameSize, hasColorBackground } from '@/utils/labels'

const props = defineProps<{ label: Label }>()
const { getColorCode } = useArticleDetailOptions()

const NAME_SIZES = [
  { maxLength: 18, size: 25 },
  { maxLength: 30, size: 22 },
  { maxLength: Infinity, size: 19 },
]

const colorCode = computed(() => getColorCode(props.label.details.color))
const background = computed(() => `url(${getBackgroundUrl(colorCode.value)})`)
const nameSize = computed(() => getNameSize(props.label.name, NAME_SIZES))

// Only on color backgrounds: the default one has no light band at the top
const showTopLine = computed(() => hasColorBackground(colorCode.value))

const deposit = computed(() => {
  const unit = props.label.details.deposit?.unit
  return unit ? `Consigne : ${formatCurrency(unit)}` : ''
})
</script>

<template>
  <div class="label" :style="{ backgroundImage: background }">
    <!-- Kept empty without a color background, so the name does not move up -->
    <div class="top">
      <template v-if="showTopLine">
        <span>{{ label.details.color }}</span>
        <span>{{ label.details.origin?.name }}</span>
      </template>
    </div>
    <div class="name" :style="{ fontSize: nameSize }">
      <span>{{ label.name }}</span>
    </div>
    <div class="price">{{ formatCurrency(label.price) }}</div>
    <div class="bottom">
      <span class="deposit">{{ deposit }}</span>
      <span class="volume">{{ formatVolume(label.details.volume) }}</span>
    </div>
  </div>
</template>

<style scoped>
.label {
  width: 360px;
  height: 250px;
  display: flex;
  flex-direction: column;
  background-size: cover;
  color: white;
  font-family: 'Local Brewery', sans-serif;
  overflow: hidden;
  print-color-adjust: exact;
}

/* Black text on the light band at the top of the color backgrounds: color left, origin right.
   No overflow: hidden, it cuts the top of the capitals */
.top {
  height: 60px;
  padding: 0 16px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  color: black;
  font-family: 'Brandon Printed', sans-serif;
  font-size: 20px;
  white-space: nowrap;
}

.name {
  flex: 1;
  min-height: 0;
  padding: 0 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
  /* The script font draws its swashes outside the letters: room above and below */
  line-height: 1.4;
}

/* No clipping: it would cut the swashes (top of the C, end of the k) */
.name span {
  text-wrap: balance;
}

.price {
  height: 75px;
  text-align: center;
  font-size: 65px;
  line-height: 75px;
}

.bottom {
  height: 30px;
  padding: 0 10px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.deposit {
  font-size: 16px;
}

.volume {
  font-size: 25px;
}
</style>
