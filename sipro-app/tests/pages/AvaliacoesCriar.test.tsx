import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import AvaliacoesCriar from '../../src/pages/avaliacoes/AvaliacoesCriar';
import { errorResponse, mockFetch, pendente } from '../helpers';

const API = 'http://127.0.0.1:5001/gerar-prova';

let downloads: string[];

function pdfResponse() {
  return new Response(new Blob(['%PDF-1.4 fake']), {
    status: 200,
    headers: { 'Content-Type': 'application/pdf' },
  });
}

beforeEach(() => {
  downloads = [];
  // jsdom não implementa URL.createObjectURL nem navegação por <a download>
  URL.createObjectURL = vi.fn(() => 'blob:fake-url');
  URL.revokeObjectURL = vi.fn();
  vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (
    this: HTMLAnchorElement,
  ) {
    downloads.push(this.download);
  });
});

const botaoGerar = () => screen.getByRole('button', { name: /gerar prova em pdf|gerando pdf/i });
const enunciados = () => screen.getAllByPlaceholderText('Digite o enunciado da questão...');
// combobox[0] = Turno; combobox[1+] = Tipo de cada questão
const tipoDaQuestao = (indice: number) => screen.getAllByRole('combobox')[indice + 1];

async function preencherMinimo(user: ReturnType<typeof userEvent.setup>) {
  await user.type(screen.getByLabelText('Título da Prova'), 'Prova de Matemática');
  await user.type(enunciados()[0], 'Quanto é 2 + 2?');
}

describe('AvaliacoesCriar: validação', () => {
  it('exige o título da prova', async () => {
    const fetchMock = mockFetch();
    const user = userEvent.setup();
    render(<AvaliacoesCriar />);

    await user.click(botaoGerar());

    expect(screen.getByText('O título da prova é obrigatório.')).toBeInTheDocument();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('exige enunciado em todas as questões', async () => {
    const fetchMock = mockFetch();
    const user = userEvent.setup();
    render(<AvaliacoesCriar />);
    await user.type(screen.getByLabelText('Título da Prova'), 'Prova');

    await user.click(botaoGerar());

    expect(screen.getByText('Todas as questões precisam de um enunciado.')).toBeInTheDocument();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('exige enunciado também na segunda questão', async () => {
    const fetchMock = mockFetch();
    const user = userEvent.setup();
    render(<AvaliacoesCriar />);
    await preencherMinimo(user);
    await user.click(screen.getByRole('button', { name: /adicionar questão/i }));

    await user.click(botaoGerar());

    expect(screen.getByText('Todas as questões precisam de um enunciado.')).toBeInTheDocument();
    expect(fetchMock).not.toHaveBeenCalled();
  });
});

describe('AvaliacoesCriar: geração do PDF', () => {
  it('envia o payload esperado pela API e baixa o arquivo', async () => {
    const fetchMock = mockFetch().mockResolvedValue(pdfResponse());
    const user = userEvent.setup();
    render(<AvaliacoesCriar />);

    await user.type(screen.getByLabelText('Título da Prova'), 'Prova de Matemática');
    fireEvent.change(screen.getByLabelText('Data'), { target: { value: '2026-12-01' } });
    await user.selectOptions(screen.getByLabelText('Turno'), 'tarde');
    await user.type(screen.getByLabelText(/Instruções/), 'Leia com atenção.');
    await user.type(enunciados()[0], 'Quanto é 2 + 2?');
    await user.type(screen.getByPlaceholderText('Alternativa A'), '3');
    await user.type(screen.getByPlaceholderText('Alternativa B'), '4');
    // C, D e E ficam vazias e devem ser filtradas

    await user.click(botaoGerar());

    expect(await screen.findByText(/Prova gerada com sucesso/)).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe(API);
    expect(init?.method).toBe('POST');
    expect(JSON.parse(init?.body as string)).toEqual({
      titulo: 'Prova de Matemática',
      data: '2026-12-01',
      turno: 'tarde',
      descricao: 'Leia com atenção.',
      questoes: [
        { tipo: 'multipla-escolha', enunciado: 'Quanto é 2 + 2?', alternativas: ['3', '4'] },
      ],
    });
    expect(downloads).toEqual(['prova_prova_de_matemática.pdf']);
    expect(URL.revokeObjectURL).toHaveBeenCalledWith('blob:fake-url');
  });

  it('mostra "Gerando PDF..." e bloqueia o botão enquanto aguarda a API', async () => {
    mockFetch().mockReturnValue(pendente());
    const user = userEvent.setup();
    render(<AvaliacoesCriar />);
    await preencherMinimo(user);

    await user.click(botaoGerar());

    expect(await screen.findByRole('button', { name: /gerando pdf/i })).toBeDisabled();
  });

  it('exibe erro quando a API responde com status de falha', async () => {
    mockFetch().mockResolvedValue(errorResponse(500, 'Internal Server Error'));
    const user = userEvent.setup();
    render(<AvaliacoesCriar />);
    await preencherMinimo(user);

    await user.click(botaoGerar());

    expect(await screen.findByText(/Falha ao gerar PDF: Erro 500: Internal Server Error/)).toBeInTheDocument();
    expect(screen.queryByText(/Prova gerada com sucesso/)).not.toBeInTheDocument();
    expect(downloads).toEqual([]);
  });

  it('exibe erro quando o servidor está fora do ar (falha de rede)', async () => {
    mockFetch().mockRejectedValue(new TypeError('Failed to fetch'));
    const user = userEvent.setup();
    render(<AvaliacoesCriar />);
    await preencherMinimo(user);

    await user.click(botaoGerar());

    expect(await screen.findByText(/Falha ao gerar PDF: Failed to fetch/)).toBeInTheDocument();
    expect(screen.getByText(/servidor está em execução/)).toBeInTheDocument();
  });

  it('limpa o erro anterior ao tentar de novo com sucesso', async () => {
    const fetchMock = mockFetch()
      .mockRejectedValueOnce(new TypeError('Failed to fetch'))
      .mockResolvedValueOnce(pdfResponse());
    const user = userEvent.setup();
    render(<AvaliacoesCriar />);
    await preencherMinimo(user);

    await user.click(botaoGerar());
    await screen.findByText(/Falha ao gerar PDF/);
    await user.click(botaoGerar());

    await waitFor(() => expect(screen.queryByText(/Falha ao gerar PDF/)).not.toBeInTheDocument());
    expect(await screen.findByText(/Prova gerada com sucesso/)).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });
});

describe('AvaliacoesCriar: questões', () => {
  it('começa com uma questão e o contador reflete as adições', async () => {
    const user = userEvent.setup();
    render(<AvaliacoesCriar />);
    expect(screen.getByText('Questão 1')).toBeInTheDocument();
    expect(screen.getByText('Nº de Questões:').querySelector('span')).toHaveTextContent('1');

    await user.click(screen.getByRole('button', { name: /adicionar questão/i }));

    expect(screen.getByText('Questão 2')).toBeInTheDocument();
    expect(screen.getByText('Nº de Questões:').querySelector('span')).toHaveTextContent('2');
  });

  it('não permite remover a única questão, mas permite remover quando há mais de uma', async () => {
    const user = userEvent.setup();
    render(<AvaliacoesCriar />);
    expect(screen.getByRole('button', { name: /remover/i })).toBeDisabled();

    await user.click(screen.getByRole('button', { name: /adicionar questão/i }));
    const remover = screen.getAllByRole('button', { name: /remover/i });
    expect(remover[0]).toBeEnabled();
    await user.click(remover[0]);

    expect(screen.queryByText('Questão 2')).not.toBeInTheDocument();
  });

  it('dissertativa e V/F escondem as alternativas e enviam lista vazia', async () => {
    const fetchMock = mockFetch().mockResolvedValue(pdfResponse());
    const user = userEvent.setup();
    render(<AvaliacoesCriar />);
    await preencherMinimo(user);
    expect(screen.getByPlaceholderText('Alternativa A')).toBeInTheDocument();

    await user.selectOptions(tipoDaQuestao(0), 'dissertativa');
    expect(screen.queryByPlaceholderText('Alternativa A')).not.toBeInTheDocument();
    await user.click(botaoGerar());

    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
    const corpo = JSON.parse(fetchMock.mock.calls[0][1]?.body as string);
    expect(corpo.questoes[0]).toEqual({
      tipo: 'dissertativa',
      enunciado: 'Quanto é 2 + 2?',
      alternativas: [],
    });
  });

  it('envia verdadeiro-falso com o tipo no formato que o PDF espera (hífen)', async () => {
    const fetchMock = mockFetch().mockResolvedValue(pdfResponse());
    const user = userEvent.setup();
    render(<AvaliacoesCriar />);
    await preencherMinimo(user);
    await user.selectOptions(tipoDaQuestao(0), 'verdadeiro-falso');

    await user.click(botaoGerar());

    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
    const corpo = JSON.parse(fetchMock.mock.calls[0][1]?.body as string);
    expect(corpo.questoes[0].tipo).toBe('verdadeiro-falso');
  });

  it('mantém o texto das demais questões ao editar uma delas', async () => {
    const user = userEvent.setup();
    render(<AvaliacoesCriar />);
    await user.click(screen.getByRole('button', { name: /adicionar questão/i }));

    await user.type(enunciados()[0], 'Primeira');
    await user.type(enunciados()[1], 'Segunda');
    await user.type(enunciados()[0], ' editada');

    expect(enunciados()[0]).toHaveValue('Primeira editada');
    expect(enunciados()[1]).toHaveValue('Segunda');
  });
});

describe('AvaliacoesCriar: segurança (XSS)', () => {
  it('não interpreta HTML digitado nos campos como marcação', async () => {
    const fetchMock = mockFetch().mockResolvedValue(pdfResponse());
    const user = userEvent.setup();
    const { container } = render(<AvaliacoesCriar />);
    await user.type(screen.getByLabelText('Título da Prova'), '<b>ousado</b>');
    await user.type(enunciados()[0], '<img src=x onerror=alert(1)>');

    await user.click(botaoGerar());

    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
    expect(container.querySelector('img')).toBeNull();
    expect(container.querySelector('b')).toBeNull();
  });
});
