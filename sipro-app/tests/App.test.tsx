import { beforeEach, describe, expect, it } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../src/App';
import { jsonResponse, mockFetch } from './helpers';

beforeEach(() => {
  // QuestoesCadastrar lista questões ao abrir; CorrecaoAutomatica falha sem câmera (esperado)
  mockFetch().mockImplementation(() => Promise.resolve(jsonResponse([])));
});

const tituloDaPagina = (container: HTMLElement) =>
  container.querySelector('.header-page-title')?.textContent;

async function entrar(user: ReturnType<typeof userEvent.setup>) {
  await user.type(screen.getByLabelText(/CPF ou E-mail/i), '12345678900');
  await user.type(screen.getByLabelText(/senha/i), '12345678');
  await user.click(screen.getByRole('button', { name: /entrar/i }));
  await screen.findByText('Olá, Vinícius!', {}, { timeout: 3000 });
}

describe('App: autenticação e navegação', () => {
  it('abre na tela de login, sem menu nem conteúdo restrito', () => {
    render(<App />);

    expect(screen.getByRole('heading', { name: /acesse sua conta/i })).toBeInTheDocument();
    expect(screen.queryByText('Olá, Vinícius!')).not.toBeInTheDocument();
    expect(screen.queryByTitle('Sair')).not.toBeInTheDocument();
  });

  it('não entra com credenciais inválidas', async () => {
    const user = userEvent.setup();
    render(<App />);

    await user.type(screen.getByLabelText(/CPF ou E-mail/i), '000');
    await user.type(screen.getByLabelText(/senha/i), 'errada');
    await user.click(screen.getByRole('button', { name: /entrar/i }));

    expect(await screen.findByText(/incorretos/i)).toBeInTheDocument();
    expect(screen.queryByText('Olá, Vinícius!')).not.toBeInTheDocument();
  });

  it('após o login mostra a página inicial', async () => {
    const user = userEvent.setup();
    const { container } = render(<App />);

    await entrar(user);

    expect(tituloDaPagina(container)).toBe('Início');
  });

  it('navega pelos cards de acesso rápido', async () => {
    const user = userEvent.setup();
    const { container } = render(<App />);
    await entrar(user);

    await user.click(screen.getByText('Avaliações', { selector: '.quick-card-title' }));

    expect(tituloDaPagina(container)).toBe('Criar Avaliação');
    expect(screen.getByText('Dados da Avaliação')).toBeInTheDocument();
  });

  it('navega pelo menu lateral até Cadastrar Questão', async () => {
    const user = userEvent.setup();
    const { container } = render(<App />);
    await entrar(user);

    await user.click(screen.getByText('Cadastrar'));

    expect(tituloDaPagina(container)).toBe('Cadastrar Questão');
    expect(await screen.findByText('Banco de Questões')).toBeInTheDocument();
  });

  it('abre a Correção Automática pelo menu', async () => {
    const user = userEvent.setup();
    const { container } = render(<App />);
    await entrar(user);

    await user.click(screen.getByText('Correção Automática', { selector: '.nav-item-label' }));

    expect(tituloDaPagina(container)).toBe('Correção Automática');
    expect(screen.getByText('Resultado da Correção')).toBeInTheDocument();
  });

  it('páginas ainda não implementadas mostram "Em Desenvolvimento" e o botão volta ao início', async () => {
    const user = userEvent.setup();
    const { container } = render(<App />);
    await entrar(user);

    await user.click(screen.getByText('Correção Manual'));
    expect(screen.getByText('Em Desenvolvimento')).toBeInTheDocument();
    expect(tituloDaPagina(container)).toBe('Correção Manual');

    await user.click(screen.getByRole('button', { name: /voltar ao início/i }));
    expect(tituloDaPagina(container)).toBe('Início');
  });

  it('sair volta ao login e o próximo acesso começa na página inicial', async () => {
    const user = userEvent.setup();
    const { container } = render(<App />);
    await entrar(user);
    await user.click(screen.getByText('Cadastrar'));

    await user.click(screen.getByTitle('Sair'));

    expect(screen.getByRole('heading', { name: /acesse sua conta/i })).toBeInTheDocument();
    await entrar(user);
    expect(tituloDaPagina(container)).toBe('Início');
  });

  it('o botão de menu (hambúrguer) abre e fecha a barra lateral', async () => {
    const user = userEvent.setup();
    const { container } = render(<App />);
    await entrar(user);
    const lateral = container.querySelector('aside.sidebar') as HTMLElement;
    expect(lateral).not.toHaveClass('open');

    await user.click(screen.getByRole('button', { name: 'Menu' }));
    expect(lateral).toHaveClass('open');

    await user.click(screen.getByText('Cadastrar')); // escolher um item fecha o menu
    await waitFor(() => expect(lateral).not.toHaveClass('open'));
  });

  it('seções do menu podem ser recolhidas', async () => {
    const user = userEvent.setup();
    const { container } = render(<App />);
    await entrar(user);
    const secao = container.querySelector('.nav-section-items') as HTMLElement;
    expect(secao).toHaveClass('open');

    // o cabeçalho da seção (aria-expanded), não o item "Questões" de Relatórios
    await user.click(screen.getByRole('button', { name: /^Questões$/, expanded: true }));

    expect(secao).not.toHaveClass('open');
  });
});
