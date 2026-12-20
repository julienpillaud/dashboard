<script setup lang="ts">
import axios from 'axios'
import Button from 'openvue/button'
import Dialog from 'openvue/dialog'
import FloatLabel from 'openvue/floatlabel'
import InputNumber from 'openvue/inputnumber'
import InputText from 'openvue/inputtext'
import Select from 'openvue/select'
import { useToast } from 'openvue/usetoast'
import { computed, ref, toRaw, watch } from 'vue'

import { useArticleDetailOptions } from '@/composables/useArticleDetailOptions'
import { useCategories } from '@/composables/useCategories'
import { useOrigins } from '@/composables/useOrigins'
import { useStores } from '@/composables/useStores'
import { useTaxes } from '@/composables/useTaxes'
import api from '@/services/api'
import type { Article } from '@/types/articles'
import type { CategoryFields } from '@/types/categories'
import type { ArticleForm } from '@/types/forms'
import { getMarginAmount, getMarginRate } from '@/utils/margins'
// =============================================================================
// Props - Emits
const props = defineProps<{
  visible: boolean
  article?: Article | null
}>()

const emit = defineEmits<{
  'update:visible': [value: boolean]
  saved: []
}>()
// =============================================================================
// Composables
const toast = useToast()

const { stores, loaded: storesLoaded } = useStores()
const { categories, loaded: categoriesLoaded } = useCategories()
const { taxes, loaded: taxesLoaded } = useTaxes()
const { origins, loaded: originsLoaded } = useOrigins()
// The stored value is the label: the code is only used for the rendering
const { colors, tastes } = useArticleDetailOptions()
// =============================================================================
// Constants
const INITIAL_FORM: ArticleForm = {
  category: null,
  name: null,
  total_cost: null,
  tax_rate: null,
  prices: {},
  distributor: null,
  details: {
    origin: null,
    color: null,
    taste: null,
    volume: { value: null, unit: null },
    alcohol_by_volume: null,
    deposit: { unit: null, crate: null, packaging: null },
  },
}

const articleToForm = (article: Article): ArticleForm => ({
  category: article.category,
  name: article.name,
  total_cost: article.total_cost,
  tax_rate: article.tax_rate,
  distributor: article.distributor,
  prices: Object.fromEntries(
    Object.entries(article.store_mapping).map(([storeId, { pos }]) => [storeId, pos.price]),
  ),
  details: {
    ...article.details,
    volume: { value: null, unit: null, ...article.details.volume },
    deposit: { unit: null, crate: null, packaging: null, ...article.details.deposit },
  },
})
// =============================================================================
// State
// The parent recreates the dialog on each opening: the form starts from the article once
// Edit mode: the values of the article when the form was opened.
// The article comes from a reactive list: structuredClone cannot copy its reactive objects
const initialForm = props.article ? articleToForm(structuredClone(toRaw(props.article))) : null
const form = ref<ArticleForm>(structuredClone(initialForm ?? INITIAL_FORM))
const recommendedPrices = ref<Record<string, number | null>>({})
const submitAttempted = ref<boolean>(false)
const saving = ref<boolean>(false)
// Number of the last prices request: the answer of an older one is outdated
let pricesRequestId = 0
// =============================================================================
// Computed
const isEditMode = computed(() => props.article != null)

// The form is shown and saved only with every list: an empty list of stores would
// let an article without prices through
const referencesLoaded = computed(
  () => storesLoaded.value && categoriesLoaded.value && taxesLoaded.value && originsLoaded.value,
)

// Edit mode: saving is useless while no value changed
const hasChanges = computed(
  () => !isEditMode.value || JSON.stringify(form.value) !== JSON.stringify(initialForm),
)

const selectedCategory = computed(() =>
  categories.value.find((c) => c.name === form.value.category),
)

const taxOptions = computed(() => taxes.value.map((t) => ({ ...t, label: `${t.rate} %` })))

const canComputePvc = computed(() =>
  [form.value.category, form.value.total_cost, form.value.tax_rate].every((v) => v != null),
)

const isFormValid = computed(() => {
  const allPricesSet = stores.value.every((store) => form.value.prices[store.id])
  return (
    referencesLoaded.value &&
    !!form.value.name &&
    !!form.value.category &&
    !!form.value.total_cost &&
    !!form.value.tax_rate &&
    allPricesSet
  )
})
// =============================================================================
// Functions
const show = (field: keyof CategoryFields) => selectedCategory.value?.fields?.[field] === true

const resetPrices = () => {
  pricesRequestId++
  recommendedPrices.value = {}
  if (!isEditMode.value) {
    form.value.prices = {}
  }
}

const fetchRecommendedPrices = async () => {
  const category = selectedCategory.value
  if (!category) return

  pricesRequestId++
  const requestId = pricesRequestId
  try {
    const responses = await Promise.all(
      stores.value.map(async (store) => {
        const response = await api.post('/pricing/recommended-price', {
          store_id: store.id,
          category_id: category.id,
          total_cost: form.value.total_cost,
          tax_rate: form.value.tax_rate,
        })
        return [store.id, response.data.recommended_price]
      }),
    )
    if (requestId !== pricesRequestId) return

    const prices = Object.fromEntries(responses)
    recommendedPrices.value = { ...prices }
    if (!isEditMode.value) {
      form.value.prices = { ...prices }
    }
  } catch (e) {
    if (requestId !== pricesRequestId) return
    // The recommended prices of the previous values would be wrong: the prices typed stay
    console.error(e)
    recommendedPrices.value = {}
    toast.add({
      severity: 'error',
      summary: 'Erreur',
      detail: 'Le calcul des prix conseillés a échoué',
      life: 5000,
    })
  }
}

const marginAmount = (storeId: string) => {
  return getMarginAmount({
    price: form.value.prices[storeId] ?? null,
    totalCost: form.value.total_cost,
    taxRate: form.value.tax_rate,
  })
}

const marginRate = (storeId: string) => {
  return getMarginRate({
    price: form.value.prices[storeId] ?? null,
    totalCost: form.value.total_cost,
    taxRate: form.value.tax_rate,
  })
}

const getPriceDiff = (storeId: string) => {
  const recommendedPrice = recommendedPrices.value[storeId]
  const price = form.value.prices[storeId]

  if (!price || !recommendedPrice) return 0
  return price - recommendedPrice
}

const priceColorClass = (storeId: string) => {
  const priceDiff = getPriceDiff(storeId)
  if (priceDiff < 0) return 'text-red-700!'
  if (priceDiff > 0) return 'text-green-700!'
  return ''
}

const closeDialog = () => {
  emit('update:visible', false)
}

const buildDetails = () => {
  const { volume, deposit, ...simple } = form.value.details

  return {
    ...Object.fromEntries(
      Object.entries(simple).map(([key, value]) => [
        key,
        show(key as keyof CategoryFields) ? value : null,
      ]),
    ),
    volume: show('volume') && volume.value != null ? volume : null,
    deposit:
      show('deposit_unit') && deposit.unit != null
        ? {
            unit: deposit.unit,
            crate: show('deposit_crate') ? deposit.crate : null,
            packaging: show('deposit_packaging') ? deposit.packaging : null,
          }
        : null,
  }
}

const getSaveErrorMessage = (error: unknown) => {
  // Deleted meanwhile: the only failure a user can meet, the form prevents the others
  if (isEditMode.value && axios.isAxiosError(error) && error.response?.status === 404) {
    return "L'article n'existe plus"
  }
  return isEditMode.value ? 'La modification a échoué' : 'La création a échoué'
}

const submitArticle = async () => {
  submitAttempted.value = true
  if (!isFormValid.value) return

  const payload = {
    ...form.value,
    details: buildDetails(),
  }

  saving.value = true
  try {
    let savedArticle: Article
    if (props.article) {
      savedArticle = (await api.put(`/articles/${props.article.id}`, payload)).data
    } else {
      savedArticle = (await api.post('/articles', payload)).data
    }
    toast.add({
      severity: 'success',
      summary: isEditMode.value ? 'Article modifié' : 'Article créé',
      detail: form.value.name,
      life: 5000,
    })
    for (const store of stores.value) {
      const storeArticle = savedArticle.store_mapping[store.id]
      if (storeArticle === undefined || storeArticle.pos.status === 'synced') continue
      toast.add({
        severity: 'warn',
        summary: 'Échec Tactill',
        detail: store.name,
      })
    }
    emit('saved')
  } catch (e) {
    console.error(e)
    toast.add({
      severity: 'error',
      summary: 'Erreur',
      detail: getSaveErrorMessage(e),
      life: 5000,
    })
  } finally {
    saving.value = false
  }
}
// =============================================================================
// Watchers
// The category is known once the categories are loaded: the prices are fetched then
watch(
  [selectedCategory, () => form.value.total_cost, () => form.value.tax_rate],
  () => {
    if (!canComputePvc.value) {
      resetPrices()
      return
    }
    fetchRecommendedPrices()
  },
  { immediate: true },
)
// =============================================================================
</script>

<template>
  <Dialog
    :visible="props.visible"
    :closable="!saving"
    :closeOnEscape="!saving"
    @update:visible="emit('update:visible', $event)"
    position="top"
    :draggable="false"
    modal
    :header="isEditMode ? 'Modifier l\'article' : 'Nouvel article'"
    class="w-[calc(100vw-2rem)] max-w-3xl"
  >
    <template v-if="referencesLoaded">
      <div class="pt-2">
        <FloatLabel variant="on">
          <Select
            inputId="category"
            v-model="form.category"
            :options="categories"
            optionLabel="name"
            optionValue="name"
            :invalid="submitAttempted && !form.category"
            filter
            showClear
            fluid
          />
          <label for="category">Catégorie</label>
        </FloatLabel>
      </div>

      <div class="flex flex-col gap-3 pt-3">
        <template v-if="selectedCategory">
          <!-- --------------------------------------------------------------- -->
          <div class="grid grid-cols-1 gap-3">
            <FloatLabel variant="on">
              <InputText
                id="article-name"
                v-model="form.name"
                :invalid="submitAttempted && !form.name"
                fluid
              />
              <label for="article-name">Nom</label>
            </FloatLabel>
            <FloatLabel variant="on">
              <InputText id="distributor" v-model="form.distributor" fluid />
              <label for="distributor">Fournisseur</label>
            </FloatLabel>
          </div>
          <!-- --------------------------------------------------------------- -->
          <!-- The grids choose their number of columns from the room they have (auto-fill):
             in the 48rem wide dialog, minmax(16rem) gives 2 columns, minmax(12rem) 3
             and minmax(9rem) (store cards) 4; all give 1 column on a phone -->
          <div class="grid grid-cols-[repeat(auto-fill,minmax(16rem,1fr))] gap-3">
            <!-- Volume -->
            <div v-if="show('volume')" class="flex gap-1">
              <FloatLabel variant="on" class="flex-1">
                <InputNumber inputId="volume-value" v-model="form.details.volume.value" fluid />
                <label for="volume-value">Volume</label>
              </FloatLabel>
              <Select
                v-model="form.details.volume.unit"
                :options="[
                  { label: 'cL', value: 'cL' },
                  { label: 'L', value: 'L' },
                ]"
                optionLabel="label"
                optionValue="value"
                class="w-24"
              />
            </div>
            <FloatLabel v-if="show('alcohol_by_volume')" variant="on">
              <InputNumber
                inputId="alcohol_by_volume"
                v-model="form.details.alcohol_by_volume"
                :min="0"
                :max="100"
                :maxFractionDigits="1"
                :step="0.1"
                suffix=" %"
                fluid
              />
              <label for="alcohol_by_volume">Alcool</label>
            </FloatLabel>
            <FloatLabel v-if="show('origin')" variant="on">
              <Select
                inputId="origin"
                v-model="form.details.origin"
                :options="origins"
                optionLabel="name"
                dataKey="name"
                filter
                showClear
                fluid
              />
              <label for="origin">Pays / Région</label>
            </FloatLabel>
            <FloatLabel v-if="show('color')" variant="on">
              <Select
                inputId="color"
                v-model="form.details.color"
                :options="colors"
                optionLabel="label"
                optionValue="label"
                showClear
                fluid
              />
              <label for="color">Couleur</label>
            </FloatLabel>
            <FloatLabel v-if="show('taste')" variant="on">
              <Select
                inputId="taste"
                v-model="form.details.taste"
                :options="tastes"
                optionLabel="label"
                optionValue="label"
                showClear
                fluid
              />
              <label for="taste">Saveur</label>
            </FloatLabel>
          </div>
          <!-- --------------------------------------------------------------- -->
          <!-- Prices -->
          <div>
            <div class="grid grid-cols-[repeat(auto-fill,minmax(16rem,1fr))] gap-3">
              <FloatLabel variant="on">
                <InputNumber
                  inputId="total_cost"
                  v-model="form.total_cost"
                  @input="(event) => (form.total_cost = (event.value as any) ?? null)"
                  :invalid="submitAttempted && !form.total_cost"
                  mode="currency"
                  currency="EUR"
                  locale="fr-FR"
                  :maxFractionDigits="4"
                  :min="0.01"
                  :step="0.1"
                  fluid
                />
                <label for="total_cost">Tarif HT</label>
              </FloatLabel>
              <FloatLabel variant="on">
                <Select
                  inputId="tax_rate"
                  v-model="form.tax_rate"
                  :options="taxOptions"
                  optionLabel="label"
                  optionValue="rate"
                  :invalid="submitAttempted && !form.tax_rate"
                  showClear
                  fluid
                />
                <label for="tax_rate">TVA</label>
              </FloatLabel>
            </div>

            <!-- One discreet card per store -->
            <div class="flex flex-col gap-3 mt-3">
              <div
                v-for="store in stores"
                :key="store.id"
                class="flex flex-col gap-3 rounded-lg border border-slate-200 p-3"
              >
                <span class="font-medium">{{ store.name }}</span>
                <div class="grid grid-cols-[repeat(auto-fill,minmax(9rem,1fr))] gap-3">
                  <FloatLabel variant="on">
                    <InputNumber
                      :inputId="`pvc-${store.id}`"
                      :modelValue="recommendedPrices[store.id]"
                      mode="currency"
                      currency="EUR"
                      locale="fr-FR"
                      disabled
                      fluid
                    />
                    <label :for="`pvc-${store.id}`">PVC</label>
                  </FloatLabel>
                  <FloatLabel variant="on">
                    <InputNumber
                      :inputId="`price-${store.id}`"
                      v-model="form.prices[store.id]"
                      :inputClass="priceColorClass(store.id)"
                      :invalid="submitAttempted && !form.prices[store.id]"
                      mode="currency"
                      currency="EUR"
                      locale="fr-FR"
                      :min="0.01"
                      :step="0.1"
                      fluid
                    />
                    <label :for="`price-${store.id}`">Prix TTC</label>
                  </FloatLabel>
                  <FloatLabel variant="on">
                    <InputNumber
                      :inputId="`margin-amount-${store.id}`"
                      :modelValue="marginAmount(store.id)"
                      mode="currency"
                      currency="EUR"
                      locale="fr-FR"
                      disabled
                      fluid
                    />
                    <label :for="`margin-amount-${store.id}`">Marge</label>
                  </FloatLabel>
                  <FloatLabel variant="on">
                    <InputNumber
                      :inputId="`margin-rate-${store.id}`"
                      :modelValue="marginRate(store.id)"
                      :maxFractionDigits="1"
                      suffix=" %"
                      disabled
                      fluid
                    />
                    <label :for="`margin-rate-${store.id}`">Taux</label>
                  </FloatLabel>
                </div>
              </div>
            </div>
          </div>
          <!-- --------------------------------------------------------------- -->
          <!-- Deposit -->
          <template v-if="show('deposit_unit')">
            <div>
              <div class="grid grid-cols-[repeat(auto-fill,minmax(12rem,1fr))] gap-3">
                <FloatLabel variant="on">
                  <InputNumber
                    v-model="form.details.deposit.unit"
                    inputId="deposit-unit"
                    mode="currency"
                    currency="EUR"
                    locale="fr-FR"
                    :min="0.01"
                    fluid
                  />
                  <label for="deposit-unit">Consigne unité</label>
                </FloatLabel>
                <FloatLabel v-if="show('deposit_crate')" variant="on">
                  <InputNumber
                    v-model="form.details.deposit.crate"
                    inputId="deposit-crate"
                    mode="currency"
                    currency="EUR"
                    locale="fr-FR"
                    :min="0.01"
                    fluid
                  />
                  <label for="deposit-crate">Consigne caisse</label>
                </FloatLabel>
                <FloatLabel v-if="show('deposit_packaging')" variant="on">
                  <Select
                    inputId="deposit-packaging"
                    v-model="form.details.deposit.packaging"
                    :options="[6, 12, 20, 24]"
                    showClear
                    fluid
                  />
                  <label for="deposit-packaging">Conditionnement</label>
                </FloatLabel>
              </div>
            </div>
          </template>
          <!-- --------------------------------------------------------------- -->
        </template>
      </div>
    </template>

    <template #footer>
      <Button label="Annuler" severity="secondary" @click="closeDialog" :disabled="saving" />
      <Button
        :label="isEditMode ? 'Enregistrer' : 'Créer'"
        :loading="saving"
        :disabled="!referencesLoaded || !hasChanges"
        @click="submitArticle"
      />
    </template>
  </Dialog>
</template>
