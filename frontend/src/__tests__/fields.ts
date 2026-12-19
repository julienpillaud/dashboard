import { flushPromises, type VueWrapper } from '@vue/test-utils'
import Button from 'openvue/button'
import InputNumber from 'openvue/inputnumber'
import Select from 'openvue/select'

// The forms are in dialogs teleported to the body: the components are found from the
// wrapper, the plain inputs from the document

export const findNumber = (wrapper: VueWrapper, inputId: string) => {
  const field = wrapper
    .findAllComponents(InputNumber)
    .find((found) => found.props('inputId') === inputId)
  if (!field) throw new Error(`No field ${inputId}`)
  return field
}

// Raw value of a number field (the input only shows it formatted)
export const numberValue = (wrapper: VueWrapper, inputId: string) => {
  return findNumber(wrapper, inputId).props('modelValue')
}

export const findSelect = (wrapper: VueWrapper, inputId: string) => {
  const field = wrapper
    .findAllComponents(Select)
    .find((found) => found.props('inputId') === inputId)
  if (!field) throw new Error(`No field ${inputId}`)
  return field
}

// Selected value of a select (the input only shows its label)
export const selectValue = (wrapper: VueWrapper, inputId: string) => {
  return findSelect(wrapper, inputId).props('modelValue')
}

export const findText = (id: string) => {
  const input = document.querySelector<HTMLInputElement>(`#${id}`)
  if (!input) throw new Error(`No field ${id}`)
  return input
}

export const textValue = (id: string) => {
  return findText(id).value
}

export const typeText = async (id: string, value: string) => {
  const input = findText(id)
  input.value = value
  input.dispatchEvent(new Event('input'))
  await flushPromises()
}

export const findButton = (wrapper: VueWrapper, label: string) => {
  const button = wrapper.findAllComponents(Button).find((found) => found.props('label') === label)
  if (!button) throw new Error(`No button ${label}`)
  return button
}

export const isDisabled = (wrapper: VueWrapper, label: string) => {
  return (findButton(wrapper, label).element as HTMLButtonElement).disabled
}

export const click = async (wrapper: VueWrapper, label: string) => {
  await findButton(wrapper, label).trigger('click')
  await flushPromises()
}
