import { expect, test } from '@playwright/test'
import { loginAsReviewer, openStudio } from './helpers'

test.describe('reject with reason', () => {
  test('requires reason and rejects draft', async ({ page }) => {
    await loginAsReviewer(page)
    await openStudio(page)

    await page.getByTestId('reject-btn').click()
    await expect(page.getByRole('alert')).toContainText(/reason/i)

    await page.getByTestId('reject-reason').fill('Claims overstate deployment experience')
    await page.getByTestId('reject-btn').click()
    await expect(page.getByTestId('approval-status')).toContainText(/Rejected/i)
  })
})
