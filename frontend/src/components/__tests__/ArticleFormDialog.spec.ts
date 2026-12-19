import Aura from '@openvue/themes/aura'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import { AxiosError, type AxiosResponse } from 'axios'
import OpenVue from 'openvue/config'
import ToastService from 'openvue/toastservice'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { reactive } from 'vue'

import {
  click,
  findNumber,
  findSelect,
  isDisabled,
  numberValue,
  selectValue,
  textValue,
  typeText,
} from '@/__tests__/fields'
import { ARTICLE, BURGUNDY, GET_RESPONSES, RECOMMENDED_PRICE, STORE } from '@/__tests__/fixtures'
import type ArticleFormDialogComponent from '@/components/ArticleFormDialog.vue'
import type { Article } from '@/types/articles'

// Shared by every fresh copy of the modules (see beforeEach)
const { api, toast } = vi.hoisted(() => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn() },
  toast: { add: vi.fn() },
}))

vi.mock('@/services/api', () => ({ default: api }))
vi.mock('openvue/usetoast', () => ({ useToast: () => toast }))

enableAutoUnmount(afterEach)
// =============================================================================
// Helpers
let ArticleFormDialog: typeof ArticleFormDialogComponent

const mountForm = (article: Article | null) => {
  return mount(ArticleFormDialog, {
    props: { visible: true, article },
    global: { plugins: [[OpenVue, { theme: { preset: Aura } }], ToastService] },
    // The dialog is teleported to the body
    attachTo: document.body,
  })
}

type Wrapper = ReturnType<typeof mountForm>

// A creation with every required field, the prices coming from the recommendation
const fillNewArticle = async (wrapper: Wrapper) => {
  await findSelect(wrapper, 'category').setValue('Vin')
  await flushPromises()
  await typeText('article-name', 'Chablis')
  await findSelect(wrapper, 'tax_rate').setValue(20)
  await findNumber(wrapper, 'total_cost').setValue(8)
  await flushPromises()
}

const httpError = (status: number) => {
  return new AxiosError('Request failed', 'ERR_BAD_RESPONSE', undefined, undefined, {
    status,
  } as AxiosResponse)
}

// The recommended prices answer only when the test says so, to choose their order
const holdRecommendedPrices = () => {
  const answers: ((price: number) => void)[] = []
  api.post.mockImplementation(() => {
    return new Promise((resolve) => {
      answers.push((price) => resolve({ data: { recommended_price: price } }))
    })
  })
  return answers
}
// =============================================================================
// Tests
beforeEach(async () => {
  vi.resetAllMocks()
  api.get.mockImplementation(async (url: string) => ({ data: GET_RESPONSES[url] }))
  api.post.mockImplementation(async (url: string) => {
    if (url === '/articles') return { data: ARTICLE }
    return { data: { recommended_price: RECOMMENDED_PRICE } }
  })
  api.put.mockResolvedValue({ data: ARTICLE })

  // The lists (stores, categories...) are cached for the whole app:
  // fresh modules give each test its own, not yet loaded
  vi.resetModules()
  ArticleFormDialog = (await import('@/components/ArticleFormDialog.vue')).default
})

describe('ArticleFormDialog opening', () => {
  it('fills the form with the article to edit, taken from a reactive list', async () => {
    // As in the articles page: the article comes from a reactive list
    const articles = reactive([ARTICLE])

    const wrapper = mountForm(articles[0]!)
    await flushPromises()

    expect(document.body.textContent).toContain("Modifier l'article")
    expect(selectValue(wrapper, 'category')).toBe('Vin')
    expect(textValue('article-name')).toBe('Pinot noir')
    expect(textValue('distributor')).toBe('Domaine')
    expect(numberValue(wrapper, 'volume-value')).toBe(75)
    expect(numberValue(wrapper, 'alcohol_by_volume')).toBe(13.5)
    expect(selectValue(wrapper, 'origin')).toEqual(BURGUNDY)
    expect(selectValue(wrapper, 'color')).toBe('Rouge')
    expect(numberValue(wrapper, 'total_cost')).toBe(6.2)
    expect(selectValue(wrapper, 'tax_rate')).toBe(20)
    expect(numberValue(wrapper, `price-${STORE.id}`)).toBe(14.9)
    expect(numberValue(wrapper, 'deposit-unit')).toBe(0.2)
    expect(numberValue(wrapper, 'deposit-crate')).toBe(3)
    expect(selectValue(wrapper, 'deposit-packaging')).toBe(6)
  })

  it('shows the recommended prices of the article to edit', async () => {
    const wrapper = mountForm(ARTICLE)
    await flushPromises()

    expect(numberValue(wrapper, `pvc-${STORE.id}`)).toBe(RECOMMENDED_PRICE)
    // Editing: the recommendation never replaces the price of the article
    expect(numberValue(wrapper, `price-${STORE.id}`)).toBe(14.9)
  })

  it('opens an empty form to create an article', async () => {
    const wrapper = mountForm(null)
    await flushPromises()

    expect(document.body.textContent).toContain('Nouvel article')
    expect(selectValue(wrapper, 'category')).toBeNull()

    // The other fields only show once a category is chosen
    await findSelect(wrapper, 'category').setValue('Vin')
    await flushPromises()

    expect(textValue('article-name')).toBe('')
    expect(textValue('distributor')).toBe('')
    expect(numberValue(wrapper, 'volume-value')).toBeNull()
    expect(numberValue(wrapper, 'alcohol_by_volume')).toBeNull()
    expect(selectValue(wrapper, 'origin')).toBeNull()
    expect(selectValue(wrapper, 'color')).toBeNull()
    expect(numberValue(wrapper, 'total_cost')).toBeNull()
    expect(selectValue(wrapper, 'tax_rate')).toBeNull()
    expect(numberValue(wrapper, `price-${STORE.id}`)).toBeUndefined()
    expect(numberValue(wrapper, 'deposit-unit')).toBeNull()
    expect(numberValue(wrapper, 'deposit-crate')).toBeNull()
    expect(selectValue(wrapper, 'deposit-packaging')).toBeNull()
  })

  it('waits for every list before showing the form and allowing to save', async () => {
    let answerStores = () => {}
    api.get.mockImplementation((url: string) => {
      if (url !== '/stores') return Promise.resolve({ data: GET_RESPONSES[url] })
      return new Promise((resolve) => {
        answerStores = () => resolve({ data: [STORE] })
      })
    })

    const wrapper = mountForm(null)
    await flushPromises()

    expect(document.querySelector('#category')).toBeNull()
    expect(isDisabled(wrapper, 'Créer')).toBe(true)

    answerStores()
    await flushPromises()

    expect(document.querySelector('#category')).not.toBeNull()
    expect(isDisabled(wrapper, 'Créer')).toBe(false)
  })
})

describe('ArticleFormDialog recommended prices', () => {
  it('fills the prices of a new article with the recommended prices', async () => {
    const wrapper = mountForm(null)
    await flushPromises()

    await fillNewArticle(wrapper)

    expect(numberValue(wrapper, `pvc-${STORE.id}`)).toBe(RECOMMENDED_PRICE)
    expect(numberValue(wrapper, `price-${STORE.id}`)).toBe(RECOMMENDED_PRICE)
  })

  it('ignores the answer of an outdated request', async () => {
    const wrapper = mountForm(null)
    await flushPromises()
    await findSelect(wrapper, 'category').setValue('Vin')
    await findSelect(wrapper, 'tax_rate').setValue(20)
    await flushPromises()
    const answers = holdRecommendedPrices()

    await findNumber(wrapper, 'total_cost').setValue(5)
    await findNumber(wrapper, 'total_cost').setValue(6)
    // The answer of the last request comes first, the outdated one after it
    answers[1]!(16)
    await flushPromises()
    answers[0]!(12)
    await flushPromises()

    expect(numberValue(wrapper, `pvc-${STORE.id}`)).toBe(16)
    expect(numberValue(wrapper, `price-${STORE.id}`)).toBe(16)
  })

  it('clears the recommended prices and warns when they cannot be computed', async () => {
    const wrapper = mountForm(ARTICLE)
    await flushPromises()
    api.post.mockRejectedValue(httpError(500))

    await findNumber(wrapper, 'total_cost').setValue(7)
    await flushPromises()

    expect(numberValue(wrapper, `pvc-${STORE.id}`)).toBeUndefined()
    expect(numberValue(wrapper, `price-${STORE.id}`)).toBe(14.9)
    expect(toast.add).toHaveBeenCalledWith(
      expect.objectContaining({ detail: 'Le calcul des prix conseillés a échoué' }),
    )
  })
})

describe('ArticleFormDialog saving', () => {
  it('creates the article with the values of the form', async () => {
    const wrapper = mountForm(null)
    await flushPromises()
    await fillNewArticle(wrapper)

    await click(wrapper, 'Créer')

    expect(api.post).toHaveBeenCalledWith('/articles', {
      category: 'Vin',
      name: 'Chablis',
      total_cost: 8,
      tax_rate: 20,
      prices: { [STORE.id]: RECOMMENDED_PRICE },
      distributor: null,
      details: {
        origin: null,
        color: null,
        taste: null,
        alcohol_by_volume: null,
        volume: null,
        deposit: null,
      },
    })
    expect(wrapper.emitted('saved')).toHaveLength(1)
  })

  it('sends nothing while a required field is missing', async () => {
    const wrapper = mountForm(null)
    await flushPromises()
    await findSelect(wrapper, 'category').setValue('Vin')
    await flushPromises()

    await click(wrapper, 'Créer')

    expect(api.post).not.toHaveBeenCalledWith('/articles', expect.anything())
    expect(wrapper.emitted('saved')).toBeUndefined()
  })

  it('only allows to save an edited article once a value changed', async () => {
    const wrapper = mountForm(ARTICLE)
    await flushPromises()

    expect(isDisabled(wrapper, 'Enregistrer')).toBe(true)

    await typeText('article-name', 'Pinot noir 2024')

    expect(isDisabled(wrapper, 'Enregistrer')).toBe(false)
  })

  it('updates the article, keeping only the details of its new category', async () => {
    const wrapper = mountForm(ARTICLE)
    await flushPromises()

    await findSelect(wrapper, 'category').setValue('Bière')
    await flushPromises()
    await click(wrapper, 'Enregistrer')

    expect(api.put).toHaveBeenCalledWith(`/articles/${ARTICLE.id}`, {
      category: 'Bière',
      name: 'Pinot noir',
      total_cost: 6.2,
      tax_rate: 20,
      prices: { [STORE.id]: 14.9 },
      distributor: 'Domaine',
      details: {
        origin: null,
        color: null,
        taste: null,
        alcohol_by_volume: 13.5,
        volume: { value: 75, unit: 'cL' },
        deposit: { unit: 0.2, crate: null, packaging: null },
      },
    })
    expect(wrapper.emitted('saved')).toHaveLength(1)
  })

  it('warns for each store the POS failed to update', async () => {
    api.put.mockResolvedValue({
      data: {
        ...ARTICLE,
        store_mapping: {
          [STORE.id]: { store_name: 'Cave', price: 14.9, status: 'out_of_sync' },
        },
      },
    })
    const wrapper = mountForm(ARTICLE)
    await flushPromises()

    await typeText('article-name', 'Pinot noir 2024')
    await click(wrapper, 'Enregistrer')

    expect(toast.add).toHaveBeenCalledWith(
      expect.objectContaining({ severity: 'warn', summary: 'Échec Tactill', detail: 'Cave' }),
    )
    expect(wrapper.emitted('saved')).toHaveLength(1)
  })

  it('tells when the edited article no longer exists', async () => {
    api.put.mockRejectedValue(httpError(404))
    const wrapper = mountForm(ARTICLE)
    await flushPromises()

    await typeText('article-name', 'Pinot noir 2024')
    await click(wrapper, 'Enregistrer')

    expect(toast.add).toHaveBeenCalledWith(
      expect.objectContaining({ severity: 'error', detail: "L'article n'existe plus" }),
    )
    expect(wrapper.emitted('saved')).toBeUndefined()
  })

  it('tells when the update failed for another reason', async () => {
    api.put.mockRejectedValue(httpError(500))
    const wrapper = mountForm(ARTICLE)
    await flushPromises()

    await typeText('article-name', 'Pinot noir 2024')
    await click(wrapper, 'Enregistrer')

    expect(toast.add).toHaveBeenCalledWith(
      expect.objectContaining({ severity: 'error', detail: 'La modification a échoué' }),
    )
    expect(wrapper.emitted('saved')).toBeUndefined()
  })
})
