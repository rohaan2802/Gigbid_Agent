import { expect, test } from '@playwright/test'
import { loginAsReviewer } from './helpers'

test.describe('degraded marketplace banner', () => {
  test('shows marketplace unavailable banner when adapter is down', async ({ page }) => {
    await loginAsReviewer(page)
    await expect(page.getByTestId('marketplace-banner')).toBeVisible({ timeout: 20_000 })
    await expect(page.getByTestId('marketplace-banner')).toContainText(/Marketplace unavailable/i)
  })
})
