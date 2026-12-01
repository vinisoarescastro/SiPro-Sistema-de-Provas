import { describe, it, expect } from 'vitest';
import { createQuestao, deleteQuestao, getQuestoes } from '../../src/services/api';
import type { Questao } from '../../src/types';
import { errorResponse, jsonResponse, mockFetch } from '../helpers';

const BASE = 'http://127.0.0.1:5001';

const questao: Questao = {
  id: 'abc',
  enunciado: 'Quanto é 2 + 2?',
  tipo: 'multipla_escolha',
  alternativas: [{ texto: '3' }, { texto: '4' }],
  gabarito: 1,
  disciplina: 'Matemática',
  nivel: 'facil',
};

describe('getQuestoes', () => {
  it('chama GET /questoes sem query string quando não há filtros', async () => {
    const fetchMock = mockFetch().mockResolvedValue(jsonResponse([questao]));

    const resultado = await getQuestoes();

    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock).toHaveBeenCalledWith(`${BASE}/questoes`);
    expect(resultado).toEqual([questao]);
  });

  it('monta a query string com disciplina e tipo (codificando acentos)', async () => {
    const fetchMock = mockFetch().mockResolvedValue(jsonResponse([]));

    await getQuestoes('Matemática', 'multipla_escolha');

    expect(fetchMock).toHaveBeenCalledWith(
      `${BASE}/questoes?disciplina=Matem%C3%A1tica&tipo=multipla_escolha`,
    );
  });

  it('envia só o filtro informado', async () => {
    const fetchMock = mockFetch().mockResolvedValue(jsonResponse([]));

    await getQuestoes(undefined, 'verdadeiro_falso');

    expect(fetchMock).toHaveBeenCalledWith(`${BASE}/questoes?tipo=verdadeiro_falso`);
  });

  it('ignora filtros vazios', async () => {
    const fetchMock = mockFetch().mockResolvedValue(jsonResponse([]));

    await getQuestoes('', '');

    expect(fetchMock).toHaveBeenCalledWith(`${BASE}/questoes`);
  });

  it('lança erro com status e texto quando o servidor responde com erro HTTP', async () => {
    mockFetch().mockResolvedValue(errorResponse(500, 'Internal Server Error'));

    await expect(getQuestoes()).rejects.toThrow(
      'Erro ao buscar questões: 500 Internal Server Error',
    );
  });

  it('propaga a falha de rede (servidor fora do ar)', async () => {
    mockFetch().mockRejectedValue(new TypeError('Failed to fetch'));

    await expect(getQuestoes()).rejects.toThrow('Failed to fetch');
  });
});

describe('createQuestao', () => {
  const semId: Omit<Questao, 'id'> = {
    enunciado: questao.enunciado,
    tipo: questao.tipo,
    alternativas: questao.alternativas,
    gabarito: questao.gabarito,
    disciplina: questao.disciplina,
    nivel: questao.nivel,
  };

  it('faz POST /questoes com JSON e devolve a questão criada', async () => {
    const fetchMock = mockFetch().mockResolvedValue(jsonResponse(questao, { status: 201 }));

    const criada = await createQuestao(semId);

    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe(`${BASE}/questoes`);
    expect(init?.method).toBe('POST');
    expect(init?.headers).toEqual({ 'Content-Type': 'application/json' });
    expect(JSON.parse(init?.body as string)).toEqual(semId);
    expect(criada).toEqual(questao);
  });

  it('lança erro quando a API rejeita o payload (422)', async () => {
    mockFetch().mockResolvedValue(errorResponse(422, 'Unprocessable Entity'));

    await expect(createQuestao(semId)).rejects.toThrow(
      'Erro ao criar questão: 422 Unprocessable Entity',
    );
  });

  it('propaga a falha de rede', async () => {
    mockFetch().mockRejectedValue(new TypeError('Failed to fetch'));

    await expect(createQuestao(semId)).rejects.toThrow('Failed to fetch');
  });
});

describe('deleteQuestao', () => {
  it('faz DELETE /questoes/<id>', async () => {
    const fetchMock = mockFetch().mockResolvedValue(jsonResponse({ mensagem: 'ok' }));

    await expect(deleteQuestao('abc')).resolves.toBeUndefined();

    expect(fetchMock).toHaveBeenCalledWith(`${BASE}/questoes/abc`, { method: 'DELETE' });
  });

  it('lança erro quando a questão não existe (404)', async () => {
    mockFetch().mockResolvedValue(errorResponse(404, 'NOT FOUND'));

    await expect(deleteQuestao('nao-existe')).rejects.toThrow(
      'Erro ao excluir questão: 404 NOT FOUND',
    );
  });
});
