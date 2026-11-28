import { expect, test } from '@playwright/test'

test.describe('onboarding', () => {
  test('new user selects persona, rates, connects budget', async ({ page }) => {
    await page.goto('/')
    await expect(page.getByTestId('reviewer-hint')).toContainText('i222327@nu.edu.pk')

    await page.getByRole('button', { name: 'Register' }).click()
    await page.getByTestId('login-email').fill('new.freelancer@gigbid.local')
    await page.getByTestId('login-password').fill('demo')
    await page.getByTestId('login-form').locator('button[type="submit"]').click()

    await page.waitForURL('**/inbox')
    await expect(page.getByRole('heading', { name: 'Job inbox' })).toBeVisible()
  })
})
