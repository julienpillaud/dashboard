<script setup lang="ts">
import { computed } from 'vue'

import { useArticleDetailOptions } from '@/composables/useArticleDetailOptions'
import type { Label } from '@/types/labels'
import { formatCurrency, formatVolume } from '@/utils/format'
import { getFlagUrl, getNameSize, getTasteStyle } from '@/utils/labels'

const props = defineProps<{ label: Label }>()
const { getTasteCode } = useArticleDetailOptions()

const NAME_SIZES = [
  { maxLength: 28, size: 15 },
  { maxLength: Infinity, size: 13 },
]

const style = computed(() => getTasteStyle(getTasteCode(props.label.details.taste)))
const nameSize = computed(() => getNameSize(props.label.name, NAME_SIZES))
const flagCode = computed(() => props.label.details.origin?.code)
</script>

<template>
  <div class="label" :style="style">
    <div class="name" :style="{ fontSize: nameSize }">
      <span>{{ label.name }}</span>
    </div>
    <div class="bottom">
      <span class="volume">{{ formatVolume(label.details.volume) }}</span>
      <span class="price">{{ formatCurrency(label.price) }}</span>
      <!-- Always present, so the price stays centered without a flag -->
      <span class="flag">
        <img v-if="flagCode" :src="getFlagUrl(flagCode)" alt="" />
      </span>
    </div>
  </div>
</template>

<style scoped>
.label {
  width: 270px;
  height: 74px;
  display: flex;
  flex-direction: column;
  font-family: 'Montserrat', sans-serif;
  overflow: hidden;
  print-color-adjust: exact;
}

.name {
  height: 38px;
  padding: 0 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
  line-height: 1.15;
}

.name span {
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  overflow: hidden;
  text-wrap: balance;
}

.bottom {
  flex: 1;
  padding: 0 5px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.volume {
  width: 60px;
  font-size: 15px;
}

.price {
  font-size: 30px;
  line-height: 1;
}

.flag {
  width: 60px;
  display: flex;
  justify-content: flex-end;
}

.flag img {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  object-fit: cover;
}
</style>
