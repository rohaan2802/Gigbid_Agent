import { expect, test } from '@playwright/test'

test.describe('auth gate', () => {
  test('invalid saved token still shows login', async ({ page }) => {
    await page.addInitScript(() => {
      localStorage.setItem('gigbid_token', 'fake-saved-session')
      sessionStorage.setItem('gigbid_token', 'fake-saved-session')
    })
    await page.goto('/inbox')
    await expect(page).toHaveURL(/\/$|\/\?/)
    await expect(page.getByTestId('login-form')).toBeVisible()
    await expect(page.getByTestId('login-email')).toBeVisible()
  })

  test('deep links redirect to login when logged out', async ({ page }) => {
    for (const path of [
      '/inbox',
      '/pipeline',
      '/messages',
      '/analytics',
      '/settings',
      '/jobs/x',
      '/studio/x',
    ]) {
      await page.goto(path)
      await expect(page.getByTestId('login-form')).toBeVisible()
    }
  })

  test('reload after visiting login still shows login form when logged out', async ({ page }) => {
    await page.goto('/')
    await expect(page.getByTestId('login-form')).toBeVisible()
    await page.reload()
    await expect(page.getByTestId('login-form')).toBeVisible()
  })

  test('favicon / document title present', async ({ page }) => {
    await page.goto('/')
    await expect(page).toHaveTitle(/GigBid/i)
    const icon = page.locator('link[rel="icon"]')
    await expect(icon).toHaveAttribute('href', /favicon/)
  })
})
