import { setActivePinia, createPinia } from 'pinia'
import { markRaw } from 'vue'
import api from '@/services/api'
import { userStoreObj } from '@/stores/users'

const answer = (status, data) => (config) =>
  Promise.reject(Object.assign(new Error('failed'), { config, response: { status, data } }))

describe('api', () => {
  let userStore

  beforeEach(() => {
    jest.spyOn(console, 'error').mockImplementation(() => {})
    setActivePinia(createPinia())
    userStore = userStoreObj()
    userStore.router = markRaw({ push: jest.fn() })
    userStore.token = 'old-token'
  })

  afterEach(() => jest.restoreAllMocks())

  it('signs out when the token is not accepted any more', async () => {
    await expect(api.get('takers/', { adapter: answer(401, { detail: 'x' }) })).rejects.toMatchObject({ status: 401 })
    expect(userStore.token).toBeNull()
  })

  it('stays signed in on other errors', async () => {
    await expect(api.get('takers/', { adapter: answer(403, { detail: 'no' }) })).rejects.toMatchObject({ message: 'no' })
    expect(userStore.token).toBe('old-token')
  })

  it('shows the first message when a field is not valid', async () => {
    const detail = [{ msg: 'Too long' }]
    await expect(api.post('users/', {}, { adapter: answer(422, { detail }) })).rejects.toMatchObject({ message: 'Too long' })
  })
})
