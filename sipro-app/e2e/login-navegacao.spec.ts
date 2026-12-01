import { expect, fazerLogin, test } from './fixtures';

test.describe('Login, navegação e redirecionamento', () => {
  test('abre no login e bloqueia credenciais inválidas', async ({ page, api }) => {
    void api;
    await fazerLogin(page, '000', 'errada');

    await expect(page.getByText(/CPF\/e-mail ou senha incorretos/)).toBeVisible();
    await expect(page.getByText('Olá, Vinícius!')).toHaveCount(0);
  });

  test('login válido leva à página inicial e o menu navega entre as telas', async ({ page, api }) => {
    void api;
    await fazerLogin(page);

    await expect(page.getByText('Olá, Vinícius!')).toBeVisible();
    await page.locator('.nav-item', { hasText: 'Cadastrar' }).click();
    await expect(page.locator('.header-page-title')).toHaveText('Cadastrar Questão');
    await page.locator('.nav-item', { hasText: 'Criar Avaliação' }).click();
    await expect(page.locator('.header-page-title')).toHaveText('Criar Avaliação');
    await page.locator('.nav-item', { hasText: 'Correção Manual' }).click();
    await expect(page.getByText('Em Desenvolvimento', { exact: true })).toBeVisible();
  });

  test('sair devolve ao login e o conteúdo restrito some', async ({ page, api }) => {
    void api;
    await fazerLogin(page);
    await expect(page.getByText('Olá, Vinícius!')).toBeVisible();

    await page.getByTitle('Sair').click();

    await expect(page.getByRole('heading', { name: /acesse sua conta/i })).toBeVisible();
    await expect(page.getByTitle('Sair')).toHaveCount(0);
  });

  // Documenta o comportamento atual: o estado de login vive só na memória do React.
  // Recarregar a página (F5) desloga a pessoa. Se passar a persistir sessão, ajuste este teste.
  test('recarregar a página volta ao login (sessão não é persistida)', async ({ page, api }) => {
    void api;
    await fazerLogin(page);
    await expect(page.getByText('Olá, Vinícius!')).toBeVisible();

    await page.reload();

    await expect(page.getByRole('heading', { name: /acesse sua conta/i })).toBeVisible();
  });
});
