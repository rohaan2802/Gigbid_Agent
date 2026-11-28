import { expect, test } from '@playwright/test'
import { loginAsReviewer, openStudio } from './helpers'

test.describe('approve proposal', () => {
  test('approves pending draft and resumes graph', async ({ page }) => {
    await loginAsReviewer(page)
    await openStudio(page)

    await page.getByTestId('approve-btn').click()
    await expect(page.getByTestId('approval-status')).toContainText(/Approval|resumed|accepted/i)
  })
})
