import { expect, fazerLogin, test } from './fixtures';

test.describe('Fluxo principal: cadastrar questão → criar avaliação → gerar e baixar PDF', () => {
  test('cadastra uma questão e ela aparece no banco', async ({ page, api }) => {
    await fazerLogin(page);
    await page.locator('.nav-item', { hasText: 'Cadastrar' }).click();

    await page.getByLabel('Disciplina').fill('Matemática');
    await page.getByLabel('Enunciado').fill('Quanto é 2 + 2?');
    await page.getByPlaceholder('Alternativa A').fill('3');
    await page.getByPlaceholder('Alternativa B').fill('4');
    await page.getByTitle('Marcar alternativa B como correta').check();
    await page.getByRole('button', { name: /salvar questão/i }).click();

    await expect(page.locator('.bank-item-text', { hasText: 'Quanto é 2 + 2?' })).toBeVisible();
    expect(api.questoes).toHaveLength(1);
    expect(api.questoes[0]).toMatchObject({
      tipo: 'multipla_escolha',
      disciplina: 'Matemática',
      gabarito: 1,
      alternativas: [{ texto: '3' }, { texto: '4' }],
    });
  });

  test('validação no formulário não chama a API', async ({ page, api }) => {
    await fazerLogin(page);
    await page.locator('.nav-item', { hasText: 'Cadastrar' }).click();

    await page.getByRole('button', { name: /salvar questão/i }).click();

    await expect(page.getByText('O enunciado é obrigatório.')).toBeVisible();
    expect(api.questoes).toHaveLength(0);
  });

  test('exclui uma questão do banco', async ({ page, api }) => {
    page.on('dialog', dialog => dialog.accept());
    await fazerLogin(page);
    await page.locator('.nav-item', { hasText: 'Cadastrar' }).click();
    await page.getByLabel('Disciplina').fill('História');
    await page.getByLabel('Enunciado').fill('Quem descobriu o Brasil?');
    await page.getByPlaceholder('Alternativa A').fill('Cabral');
    await page.getByPlaceholder('Alternativa B').fill('Colombo');
    await page.getByRole('button', { name: /salvar questão/i }).click();
    await expect(page.locator('.bank-item')).toHaveCount(1);

    // o botão da questão na lista, não o item "Excluir" do menu lateral
    await page.locator('.bank-item').getByRole('button', { name: /excluir/i }).click();

    await expect(page.locator('.bank-item')).toHaveCount(0);
    expect(api.questoes).toHaveLength(0);
  });

  test('cria a avaliação, gera o PDF e dispara o download', async ({ page, api }) => {
    await fazerLogin(page);
    await page.locator('.nav-item', { hasText: 'Criar Avaliação' }).click();

    await page.getByLabel('Título da Prova').fill('Prova de Matemática');
    await page.getByLabel('Data', { exact: true }).fill('2026-12-01');
    await page.getByLabel('Turno', { exact: true }).selectOption('tarde');
    await page.getByPlaceholder('Digite o enunciado da questão...').first().fill('Quanto é 2 + 2?');
    await page.getByPlaceholder('Alternativa A').fill('3');
    await page.getByPlaceholder('Alternativa B').fill('4');

    const download = page.waitForEvent('download');
    await page.getByRole('button', { name: /gerar prova em pdf/i }).click();

    expect((await download).suggestedFilename()).toBe('prova_prova_de_matemática.pdf');
    await expect(page.getByText(/Prova gerada com sucesso/)).toBeVisible();
    expect(api.provasGeradas).toEqual([
      {
        titulo: 'Prova de Matemática',
        data: '2026-12-01',
        turno: 'tarde',
        descricao: '',
        questoes: [{ tipo: 'multipla-escolha', enunciado: 'Quanto é 2 + 2?', alternativas: ['3', '4'] }],
      },
    ]);
  });

  test('mostra erro quando a API de geração está fora do ar', async ({ page, api }) => {
    void api;
    await page.route(/127\.0\.0\.1:5001\/gerar-prova/, route => route.abort('connectionrefused'));
    await fazerLogin(page);
    await page.locator('.nav-item', { hasText: 'Criar Avaliação' }).click();
    await page.getByLabel('Título da Prova').fill('Prova');
    await page.getByPlaceholder('Digite o enunciado da questão...').first().fill('Pergunta');

    await page.getByRole('button', { name: /gerar prova em pdf/i }).click();

    await expect(page.getByText(/Falha ao gerar PDF/)).toBeVisible();
  });
});

test.describe('Correção automática (câmera falsa do Chromium)', () => {
  test('captura um quadro, envia à API e mostra a pontuação', async ({ page, api }) => {
    await fazerLogin(page);
    await page.locator('.nav-item', { hasText: 'Correção Automática' }).click();
    await expect(page.getByText('AO VIVO')).toBeVisible();

    await page.getByRole('button', { name: /processar gabarito/i }).click();

    await expect(page.getByText('24.0')).toBeVisible();
    expect(api.correcoes).toHaveLength(1);
    // o frontend envia só o base64 (sem 'data:image/jpeg;base64,')
    const { imagem } = api.correcoes[0] as { imagem: string };
    expect(imagem.length).toBeGreaterThan(100);
    expect(imagem.startsWith('data:')).toBe(false);
  });
});
