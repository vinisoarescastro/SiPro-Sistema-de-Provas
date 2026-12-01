/**
 * Acessibilidade com axe-core (regras WCAG 2.0/2.1 A e AA).
 * Contraste de cor fica de fora porque o jsdom não calcula estilos; cubra com o Playwright.
 *
 * Os testes marcados com `it.fails` documentam problemas reais encontrados na leitura do
 * código: rótulos <label> sem associação (htmlFor) e botões só com ícone, sem nome acessível.
 * Quando corrigir, troque `it.fails` por `it`.
 */
import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import axe from 'axe-core';
import Login from '../src/pages/Login';
import QuestoesCadastrar from '../src/pages/questoes/QuestoesCadastrar';
import AvaliacoesCriar from '../src/pages/avaliacoes/AvaliacoesCriar';
import { jsonResponse, mockFetch } from './helpers';

async function violacoes(container: HTMLElement) {
  const resultado = await axe.run(container, {
    runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] },
    rules: { 'color-contrast': { enabled: false } },
  });
  return resultado.violations.map(v => ({
    regra: v.id,
    impacto: v.impact,
    elementos: v.nodes.map(n => n.target.join(' ')),
  }));
}

describe('Acessibilidade (axe)', () => {
  it('Login não tem violações', async () => {
    const { container } = render(<Login onLogin={vi.fn()} />);
    expect(await violacoes(container)).toEqual([]);
  });

  it.fails('Cadastrar Questão não tem violações', async () => {
    mockFetch().mockResolvedValue(jsonResponse([]));
    const { container } = render(<QuestoesCadastrar />);
    await screen.findByText('Nenhuma questão encontrada.');
    // hoje: <select> do filtro sem rótulo e botão da lupa sem nome acessível
    expect(await violacoes(container)).toEqual([]);
  });

  it.fails('Criar Avaliação não tem violações', async () => {
    const { container } = render(<AvaliacoesCriar />);
    // hoje: <label> de Tipo/Enunciado/Alternativas sem htmlFor, controles sem rótulo associado
    expect(await violacoes(container)).toEqual([]);
  });
});
