import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import QuestoesCadastrar from '../../src/pages/questoes/QuestoesCadastrar';
import * as api from '../../src/services/api';
import type { Questao } from '../../src/types';
import { pendente } from '../helpers';

vi.mock('../../src/services/api', () => ({
  getQuestoes: vi.fn(),
  createQuestao: vi.fn(),
  deleteQuestao: vi.fn(),
}));

const getQuestoes = vi.mocked(api.getQuestoes);
const createQuestao = vi.mocked(api.createQuestao);
const deleteQuestao = vi.mocked(api.deleteQuestao);

const questaoME: Questao = {
  id: 'q1',
  enunciado: 'Quanto é 2 + 2?',
  tipo: 'multipla_escolha',
  alternativas: [{ texto: '3' }, { texto: '4' }],
  gabarito: 1,
  disciplina: 'Matemática',
  nivel: 'facil',
};

const questaoVF: Questao = {
  id: 'q2',
  enunciado: 'A Terra é redonda.',
  tipo: 'verdadeiro_falso',
  alternativas: [{ texto: 'Verdadeiro' }, { texto: 'Falso' }],
  gabarito: true,
  disciplina: 'Geografia',
  nivel: 'dificil',
};

beforeEach(() => {
  getQuestoes.mockReset().mockResolvedValue([]);
  createQuestao.mockReset().mockResolvedValue(questaoME);
  deleteQuestao.mockReset().mockResolvedValue(undefined);
});

async function montar() {
  const user = userEvent.setup();
  const utils = render(<QuestoesCadastrar />);
  await waitFor(() => expect(getQuestoes).toHaveBeenCalled());
  return { user, ...utils };
}

const botaoSalvar = () => screen.getByRole('button', { name: /salvar questão|salvando/i });
const alternativas = () => screen.getAllByPlaceholderText(/^Alternativa [A-E]$/);

async function preencherBasico(user: ReturnType<typeof userEvent.setup>) {
  await user.type(screen.getByLabelText('Disciplina'), 'Física');
  await user.type(screen.getByLabelText('Enunciado'), 'Qual a unidade de força?');
}

describe('QuestoesCadastrar: banco de questões', () => {
  it('carrega as questões ao montar, sem filtros', async () => {
    await montar();
    expect(getQuestoes).toHaveBeenCalledWith(undefined, undefined);
  });

  it('mostra o estado de carregamento enquanto a API não responde', async () => {
    getQuestoes.mockReturnValue(pendente());
    render(<QuestoesCadastrar />);
    expect(await screen.findByText('Carregando questões...')).toBeInTheDocument();
  });

  it('mostra o estado vazio quando não há questões', async () => {
    await montar();
    expect(await screen.findByText('Nenhuma questão encontrada.')).toBeInTheDocument();
  });

  it('lista as questões com disciplina, tipo e nível', async () => {
    getQuestoes.mockResolvedValue([questaoME, questaoVF]);
    await montar();

    expect(await screen.findByText('Quanto é 2 + 2?')).toBeInTheDocument();
    expect(screen.getByText('A Terra é redonda.')).toBeInTheDocument();
    expect(screen.getByText('Múltipla Escolha', { ignore: 'option' })).toBeInTheDocument();
    expect(screen.getByText('V/F', { ignore: 'option' })).toBeInTheDocument();
    expect(screen.getByText('Fácil', { ignore: 'option' })).toBeInTheDocument();
    expect(screen.getByText('Difícil', { ignore: 'option' })).toBeInTheDocument();
  });

  it('se a API estiver fora do ar, mostra o estado vazio sem quebrar a tela', async () => {
    getQuestoes.mockRejectedValue(new TypeError('Failed to fetch'));
    await montar();

    expect(await screen.findByText('Nenhuma questão encontrada.')).toBeInTheDocument();
    expect(screen.getByText(/servidor está em execução/i)).toBeInTheDocument();
  });

  it('filtra por disciplina e tipo ao clicar na lupa', async () => {
    const { user, container } = await montar();

    await user.type(screen.getByPlaceholderText('Filtrar disciplina...'), 'Matemática');
    await user.selectOptions(screen.getByDisplayValue('Todos os tipos'), 'multipla_escolha');
    await user.click(container.querySelector('.bank-filters button') as HTMLElement);

    await waitFor(() =>
      expect(getQuestoes).toHaveBeenLastCalledWith('Matemática', 'multipla_escolha'),
    );
  });

  it('filtra ao pressionar Enter no campo de disciplina', async () => {
    const { user } = await montar();

    await user.type(screen.getByPlaceholderText('Filtrar disciplina...'), 'História{Enter}');

    await waitFor(() => expect(getQuestoes).toHaveBeenLastCalledWith('História', undefined));
  });
});

describe('QuestoesCadastrar: validação do formulário', () => {
  it('exige o enunciado', async () => {
    const { user } = await montar();
    await user.click(botaoSalvar());

    expect(screen.getByText('O enunciado é obrigatório.')).toBeInTheDocument();
    expect(createQuestao).not.toHaveBeenCalled();
  });

  it('exige a disciplina', async () => {
    const { user } = await montar();
    await user.type(screen.getByLabelText('Enunciado'), 'Algum enunciado');
    await user.click(botaoSalvar());

    expect(screen.getByText('A disciplina é obrigatória.')).toBeInTheDocument();
    expect(createQuestao).not.toHaveBeenCalled();
  });

  it('trata enunciado só com espaços como vazio', async () => {
    const { user } = await montar();
    await user.type(screen.getByLabelText('Enunciado'), '    ');
    await user.click(botaoSalvar());

    expect(screen.getByText('O enunciado é obrigatório.')).toBeInTheDocument();
  });

  it('exige pelo menos 2 alternativas preenchidas', async () => {
    const { user } = await montar();
    await preencherBasico(user);
    await user.type(screen.getByPlaceholderText('Alternativa A'), 'única');
    await user.click(botaoSalvar());

    expect(screen.getByText('Adicione pelo menos 2 alternativas.')).toBeInTheDocument();
    expect(createQuestao).not.toHaveBeenCalled();
  });
});

describe('QuestoesCadastrar: cadastro', () => {
  it('cadastra múltipla escolha enviando o payload esperado pela API', async () => {
    const { user } = await montar();
    await user.type(screen.getByLabelText('Disciplina'), '  Física ');
    await user.selectOptions(screen.getByLabelText('Nível'), 'dificil');
    await user.type(screen.getByLabelText('Enunciado'), 'Qual a unidade de força?');
    await user.type(screen.getByPlaceholderText('Alternativa A'), 'Joule');
    await user.type(screen.getByPlaceholderText('Alternativa B'), 'Watt');
    await user.type(screen.getByPlaceholderText('Alternativa C'), 'Newton');
    await user.type(screen.getByPlaceholderText('Alternativa D'), 'Pascal');
    await user.click(screen.getByTitle('Marcar alternativa C como correta'));

    await user.click(botaoSalvar());

    await waitFor(() =>
      expect(createQuestao).toHaveBeenCalledWith({
        enunciado: 'Qual a unidade de força?',
        disciplina: 'Física',
        nivel: 'dificil',
        tipo: 'multipla_escolha',
        alternativas: [{ texto: 'Joule' }, { texto: 'Watt' }, { texto: 'Newton' }, { texto: 'Pascal' }],
        gabarito: 2,
      }),
    );
  });

  it('após salvar limpa o formulário e recarrega a lista', async () => {
    const { user } = await montar();
    await preencherBasico(user);
    await user.type(screen.getByPlaceholderText('Alternativa A'), 'Newton');
    await user.type(screen.getByPlaceholderText('Alternativa B'), 'Joule');

    await user.click(botaoSalvar());

    await waitFor(() => expect(getQuestoes).toHaveBeenCalledTimes(2)); // montagem + recarga
    expect(screen.getByLabelText('Enunciado')).toHaveValue('');
    expect(screen.getByLabelText('Disciplina')).toHaveValue('');
  });

  // BUG conhecido: handleSubmit chama setFeedback(sucesso) e logo em seguida resetForm(),
  // que faz setFeedback(null). A mensagem de sucesso nunca chega a ser exibida.
  // Quando corrigir, troque `it.fails` por `it`.
  it.fails('mostra a mensagem de sucesso após salvar', async () => {
    const { user } = await montar();
    await preencherBasico(user);
    await user.type(screen.getByPlaceholderText('Alternativa A'), 'Newton');
    await user.type(screen.getByPlaceholderText('Alternativa B'), 'Joule');

    await user.click(botaoSalvar());

    expect(
      await screen.findByText('Questão cadastrada com sucesso!', {}, { timeout: 500 }),
    ).toBeInTheDocument();
  });

  it('cadastra verdadeiro/falso com as alternativas fixas e o gabarito booleano', async () => {
    const { user } = await montar();
    await preencherBasico(user);
    await user.selectOptions(screen.getByLabelText('Tipo'), 'verdadeiro_falso');
    expect(screen.queryByPlaceholderText('Alternativa A')).not.toBeInTheDocument();
    await user.click(screen.getByLabelText('Falso'));

    await user.click(botaoSalvar());

    await waitFor(() =>
      expect(createQuestao).toHaveBeenCalledWith(
        expect.objectContaining({
          tipo: 'verdadeiro_falso',
          alternativas: [{ texto: 'Verdadeiro' }, { texto: 'Falso' }],
          gabarito: false,
        }),
      ),
    );
  });

  it('mostra "Salvando..." e bloqueia o botão durante o envio', async () => {
    createQuestao.mockReturnValue(pendente());
    const { user } = await montar();
    await preencherBasico(user);
    await user.type(screen.getByPlaceholderText('Alternativa A'), 'a');
    await user.type(screen.getByPlaceholderText('Alternativa B'), 'b');

    await user.click(botaoSalvar());

    expect(await screen.findByRole('button', { name: /salvando/i })).toBeDisabled();
  });

  it('exibe a mensagem de erro da API e preserva o que foi digitado', async () => {
    createQuestao.mockRejectedValue(new Error('Erro ao criar questão: 422 Unprocessable Entity'));
    const { user } = await montar();
    await preencherBasico(user);
    await user.type(screen.getByPlaceholderText('Alternativa A'), 'a');
    await user.type(screen.getByPlaceholderText('Alternativa B'), 'b');

    await user.click(botaoSalvar());

    expect(await screen.findByText(/422 Unprocessable Entity/)).toBeInTheDocument();
    expect(screen.getByLabelText('Enunciado')).toHaveValue('Qual a unidade de força?');
  });

  it('o botão Cancelar limpa o formulário', async () => {
    const { user } = await montar();
    await preencherBasico(user);

    await user.click(screen.getByRole('button', { name: /cancelar/i }));

    expect(screen.getByLabelText('Enunciado')).toHaveValue('');
  });

  // BUG conhecido: payload.gabarito usa o índice do formulário (que inclui alternativas
  // vazias), mas payload.alternativas é filtrada. Marcando a alternativa C com a B vazia,
  // a API recebe 2 alternativas e gabarito 2 (fora do intervalo) ou aponta a alternativa errada.
  // Quando corrigir, troque `it.fails` por `it`.
  it.fails('o gabarito acompanha a alternativa marcada mesmo havendo alternativa vazia antes dela', async () => {
    const { user } = await montar();
    await preencherBasico(user);
    await user.type(screen.getByPlaceholderText('Alternativa A'), 'Primeira');
    // B fica vazia de propósito
    await user.type(screen.getByPlaceholderText('Alternativa C'), 'Terceira');
    await user.click(screen.getByTitle('Marcar alternativa C como correta'));

    await user.click(botaoSalvar());

    await waitFor(() => expect(createQuestao).toHaveBeenCalled());
    const enviado = createQuestao.mock.calls[0][0];
    expect(enviado.alternativas).toEqual([{ texto: 'Primeira' }, { texto: 'Terceira' }]);
    expect(enviado.gabarito).toBe(1); // índice de "Terceira" na lista enviada
  });
});

describe('QuestoesCadastrar: alternativas dinâmicas', () => {
  it('começa com 4 alternativas e permite chegar a 5', async () => {
    const { user } = await montar();
    expect(alternativas()).toHaveLength(4);

    await user.click(screen.getByRole('button', { name: /adicionar alternativa/i }));

    expect(alternativas()).toHaveLength(5);
    expect(screen.queryByRole('button', { name: /adicionar alternativa/i })).not.toBeInTheDocument();
  });

  it('permite remover até restarem 2 alternativas', async () => {
    const { user } = await montar();

    await user.click(screen.getAllByTitle('Remover alternativa')[0]);
    await user.click(screen.getAllByTitle('Remover alternativa')[0]);

    expect(alternativas()).toHaveLength(2);
    screen.getAllByTitle('Remover alternativa').forEach(botao => expect(botao).toBeDisabled());
  });

  it('ajusta o gabarito quando a alternativa marcada é a última e ela é removida', async () => {
    const { user } = await montar();
    await user.click(screen.getByTitle('Marcar alternativa D como correta'));

    await user.click(screen.getAllByTitle('Remover alternativa')[3]);

    expect(screen.getByTitle('Marcar alternativa C como correta')).toBeChecked();
  });
});

describe('QuestoesCadastrar: exclusão', () => {
  beforeEach(() => {
    getQuestoes.mockResolvedValue([questaoME]);
  });

  it('não exclui se o usuário cancelar a confirmação', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(false);
    const { user } = await montar();

    await user.click(await screen.findByRole('button', { name: /excluir/i }));

    expect(deleteQuestao).not.toHaveBeenCalled();
  });

  it('exclui após confirmar e recarrega a lista', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true);
    const { user } = await montar();

    await user.click(await screen.findByRole('button', { name: /excluir/i }));

    await waitFor(() => expect(deleteQuestao).toHaveBeenCalledWith('q1'));
    await waitFor(() => expect(getQuestoes).toHaveBeenCalledTimes(2));
  });

  it('avisa com alert quando a exclusão falha', async () => {
    vi.spyOn(window, 'confirm').mockReturnValue(true);
    const alerta = vi.spyOn(window, 'alert').mockImplementation(() => {});
    deleteQuestao.mockRejectedValue(new Error('Erro ao excluir questão: 404 NOT FOUND'));
    const { user } = await montar();

    await user.click(await screen.findByRole('button', { name: /excluir/i }));

    await waitFor(() => expect(alerta).toHaveBeenCalledWith('Erro ao excluir questão: 404 NOT FOUND'));
  });
});

describe('QuestoesCadastrar: segurança (XSS)', () => {
  it('exibe HTML do enunciado como texto, sem criar elementos', async () => {
    const malicioso = '<img src=x onerror="window.__xss = true"><script>window.__xss = true</script>';
    getQuestoes.mockResolvedValue([{ ...questaoME, enunciado: malicioso }]);
    const { container } = await montar();

    const item = await screen.findByText(malicioso);
    expect(item).toBeInTheDocument();
    expect(within(container).queryByRole('img')).not.toBeInTheDocument();
    expect(container.querySelector('.bank-item-text img, .bank-item-text script')).toBeNull();
    expect((window as unknown as { __xss?: boolean }).__xss).toBeUndefined();
  });
});
