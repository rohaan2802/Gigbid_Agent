import { expect, test } from '@playwright/test'
import { loginAsReviewer, openStudio } from './helpers'

test.describe('edit draft', () => {
  test('saves cover letter edits via approval panel', async ({ page }) => {
    await loginAsReviewer(page)
    await openStudio(page)

    const editor = page.getByTestId('draft-editor')
    await editor.fill(
      'Edited opening — I can deliver a reproducible churn baseline with clear evaluation notes [[evidence-001]].',
    )
    await page.getByTestId('edit-btn').click()
    await expect(page.getByTestId('approval-status')).toBeVisible()
    await expect(editor).toHaveValue(/Edited opening/)
  })
})
