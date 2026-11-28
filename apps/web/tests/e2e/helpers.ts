import { expect, type Page } from '@playwright/test'

export async function loginAsReviewer(page: Page) {
  await page.goto('/')
  await expect(page.getByTestId('login-form')).toBeVisible()
  await page.getByTestId('login-email').fill('i222327@nu.edu.pk')
  await page.getByTestId('login-password').fill('i222327@nu.edu.pk')
  await page.getByTestId('login-form').locator('button[type="submit"]').click()
  await page.waitForURL(/\/inbox/, { timeout: 30_000 })
  await expect(page.getByRole('link', { name: 'GigBid' })).toBeVisible()
}

export async function openStudio(page: Page, jobId = 'sample-job-001') {
  // Client-side navigate — full page.goto remounts React and wipes in-memory session
  const path = `/studio/${jobId}`
  await page.waitForFunction(() => typeof (window as Window & { __gigbidNavigate?: unknown }).__gigbidNavigate === 'function')
  await page.evaluate((to) => {
    const w = window as Window & { __gigbidNavigate?: (p: string) => void }
    w.__gigbidNavigate!(to)
  }, path)
  await expect(page).toHaveURL(new RegExp(`/studio/${jobId}`))
  await expect(page.getByTestId('draft-editor')).toBeVisible({ timeout: 30_000 })
}
