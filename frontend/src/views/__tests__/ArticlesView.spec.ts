import Aura from '@openvue/themes/aura'
import { enableAutoUnmount, flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import OpenVue from 'openvue/config'
import ToastService from 'openvue/toastservice'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { click, numberValue, selectValue, textValue } from '@/__tests__/fields'
import { ARTICLE, GET_RESPONSES, STORE } from '@/__tests__/fixtures'
import type { Article } from '@/types/articles'
import type ArticlesViewComponent from '@/views/ArticlesView.vue'

// Shared by every fresh copy of the modules (see beforeEach)
const { api, toast } = vi.hoisted(() => ({
  api: { get: vi.fn(), post: vi.fn(), put: vi.fn() },
  toast: { add: vi.fn() },
}))

vi.mock('@/services/api', () => ({ default: api }))
vi.mock('openvue/usetoast', () => ({ useToast: () => toast }))

enableAutoUnmount(afterEach)
// =============================================================================
// Data
const OTHER_ARTICLE: Article = {
  ...ARTICLE,
  id: '0193f5a0-7c3e-7b1a-9d2e-4f5a6b7c8d06',
  name: 'Chablis',
  total_cost: 8,
  distributor: 'Domaine Laroche',
  details: { ...ARTICLE.details, origin: null, color: null },
  store_mapping: {
    [STORE.id]: { store_name: 'Cave', price: 19.5, status: 'synced' },
  },
}
// =============================================================================
// Helpers
let ArticlesView: typeof ArticlesViewComponent

const mountPage = () => {
  return mount(ArticlesView, {
    global: {
      plugins: [[OpenVue, { theme: { preset: Aura } }], ToastService],
      // The navigation needs the router, the panels are for the anomalies tab
      stubs: { AppNav: true, AnomalyDrawer: true, OrphanDrawer: true },
    },
    attachTo: document.body,
  })
}

const clickRow = async (wrapper: VueWrapper, name: string) => {
  const row = wrapper.findAll('tbody tr').find((found) => found.text().includes(name))
  if (!row) throw new Error(`No row ${name}`)
  await row.trigger('click')
  await flushPromises()
}
// =============================================================================
// Tests
beforeEach(async () => {
  vi.resetAllMocks()
  api.get.mockImplementation(async (url: string, config?: { params?: { filter?: string } }) => {
    if (url === '/articles' && config?.params?.filter) return { data: { items: [], total: 0 } }
    if (url === '/articles') return { data: { items: [ARTICLE, OTHER_ARTICLE], total: 2 } }
    if (url === '/orphans') return { data: [] }
    return { data: GET_RESPONSES[url] }
  })
  api.post.mockResolvedValue({ data: { recommended_price: 14 } })

  // The lists and the search are cached for the whole app:
  // fresh modules give each test its own
  vi.resetModules()
  ArticlesView = (await import('@/views/ArticlesView.vue')).default
})

describe('ArticlesView article form', () => {
  it('shows the clicked article each time the form is opened', async () => {
    const wrapper = mountPage()
    await flushPromises()

    await clickRow(wrapper, 'Pinot noir')
    expect(textValue('article-name')).toBe('Pinot noir')

    await click(wrapper, 'Annuler')
    await clickRow(wrapper, 'Chablis')

    expect(textValue('article-name')).toBe('Chablis')
    expect(textValue('distributor')).toBe('Domaine Laroche')
    expect(numberValue(wrapper, 'total_cost')).toBe(8)
    expect(selectValue(wrapper, 'origin')).toBeNull()
    expect(numberValue(wrapper, `price-${STORE.id}`)).toBe(19.5)
  })

  it('opens an empty form to create an article after editing one', async () => {
    const wrapper = mountPage()
    await flushPromises()

    await clickRow(wrapper, 'Pinot noir')
    expect(textValue('article-name')).toBe('Pinot noir')

    await click(wrapper, 'Annuler')
    await click(wrapper, 'Nouveau')

    expect(document.body.textContent).toContain('Nouvel article')
    expect(selectValue(wrapper, 'category')).toBeNull()
  })
})
