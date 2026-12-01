import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import CorrecaoAutomatica from '../../src/pages/correcoes/CorrecaoAutomatica';
import { errorResponse, jsonResponse, mockFetch, pendente } from '../helpers';

const API = 'http://127.0.0.1:5000/processar';

const parar = vi.fn();
const stream = { getTracks: () => [{ stop: parar }] } as unknown as MediaStream;
let getUserMedia: ReturnType<typeof vi.fn>;

function definirCamera(impl: () => Promise<MediaStream>) {
  getUserMedia = vi.fn(impl);
  Object.defineProperty(navigator, 'mediaDevices', {
    configurable: true,
    value: { getUserMedia },
  });
}

function mockCanvas(contexto: unknown = { drawImage: vi.fn() }) {
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockImplementation(
    (() => contexto) as unknown as HTMLCanvasElement['getContext'],
  );
  vi.spyOn(HTMLCanvasElement.prototype, 'toDataURL').mockReturnValue(
    'data:image/jpeg;base64,QUJD',
  );
}

beforeEach(() => {
  parar.mockReset();
  definirCamera(() => Promise.resolve(stream));
  mockCanvas();
});

const botaoProcessar = () => screen.getByRole('button', { name: /processar gabarito|processando/i });

async function montarComCamera() {
  const user = userEvent.setup();
  const utils = render(<CorrecaoAutomatica />);
  await screen.findByText('AO VIVO');
  return { user, ...utils };
}

describe('CorrecaoAutomatica: câmera', () => {
  it('solicita a câmera traseira ao montar e mostra "AO VIVO"', async () => {
    await montarComCamera();

    expect(getUserMedia).toHaveBeenCalledWith(
      expect.objectContaining({ video: expect.objectContaining({ facingMode: 'environment' }) }),
    );
    expect(botaoProcessar()).toBeEnabled();
  });

  it.each([
    ['NotAllowedError', /Permissão de câmera negada/],
    ['NotFoundError', /Nenhuma câmera encontrada/],
    ['AbortError', /Não foi possível acessar a câmera/],
  ])('mostra mensagem amigável para %s', async (nome, mensagem) => {
    definirCamera(() => Promise.reject(new DOMException('falhou', nome)));
    render(<CorrecaoAutomatica />);

    expect(await screen.findByText(mensagem)).toBeInTheDocument();
    expect(screen.getByText('Câmera não disponível')).toBeInTheDocument();
    expect(botaoProcessar()).toBeDisabled();
  });

  it('permite tentar de novo com o botão "Ativar câmera"', async () => {
    definirCamera(() => Promise.reject(new DOMException('negado', 'NotAllowedError')));
    const user = userEvent.setup();
    render(<CorrecaoAutomatica />);
    await screen.findByText(/Permissão de câmera negada/);

    definirCamera(() => Promise.resolve(stream));
    await user.click(screen.getByRole('button', { name: /ativar câmera/i }));

    expect(await screen.findByText('AO VIVO')).toBeInTheDocument();
    expect(screen.queryByText(/Permissão de câmera negada/)).not.toBeInTheDocument();
  });

  it('libera a câmera (stop nas tracks) ao sair da tela', async () => {
    const { unmount } = await montarComCamera();

    unmount();

    expect(parar).toHaveBeenCalledTimes(1);
  });

  // BUG conhecido: startCamera atribui video.srcObject antes de setCameraAtiva(true), mas o
  // <video> só é renderizado depois disso (videoRef.current ainda é null). A imagem ao vivo
  // nunca recebe o stream. Quando corrigir, troque `it.fails` por `it`.
  it.fails('conecta o stream da câmera ao elemento <video>', async () => {
    const { container } = await montarComCamera();

    const video = container.querySelector('video') as HTMLVideoElement;
    expect(video.srcObject).toBe(stream);
  });
});

describe('CorrecaoAutomatica: processamento', () => {
  it('captura o quadro, envia só o base64 e mostra o resultado', async () => {
    const fetchMock = mockFetch().mockResolvedValue(
      jsonResponse({ acertos: 3, erros: 2, pontuacao: 18 }),
    );
    const { user, container } = await montarComCamera();

    await user.click(botaoProcessar());

    expect(await screen.findByText('18.0')).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe(API);
    expect(init?.method).toBe('POST');
    // o frontend remove o prefixo "data:image/jpeg;base64," antes de enviar
    expect(JSON.parse(init?.body as string)).toEqual({ imagem: 'QUJD' });
    expect(container.querySelector('.score-box-success .score-num')).toHaveTextContent('3');
    expect(container.querySelector('.score-box-error .score-num')).toHaveTextContent('2');
    expect(container.querySelector('.score-box-brand .score-num')).toHaveTextContent('5');
  });

  it('mostra "Processando..." e bloqueia o botão durante o envio', async () => {
    mockFetch().mockReturnValue(pendente<Response>());
    const { user } = await montarComCamera();

    await user.click(botaoProcessar());

    expect(await screen.findByRole('button', { name: /processando/i })).toBeDisabled();
  });

  it('exibe erro quando a API de correção responde com falha HTTP', async () => {
    mockFetch().mockResolvedValue(errorResponse(500, 'INTERNAL SERVER ERROR'));
    const { user } = await montarComCamera();

    await user.click(botaoProcessar());

    expect(await screen.findByText(/Falha no processamento: Erro 500/)).toBeInTheDocument();
    expect(screen.queryByText('PONTUAÇÃO FINAL')).not.toBeInTheDocument();
  });

  it('exibe erro quando a API está fora do ar', async () => {
    mockFetch().mockRejectedValue(new TypeError('Failed to fetch'));
    const { user } = await montarComCamera();

    await user.click(botaoProcessar());

    expect(await screen.findByText(/Falha no processamento: Failed to fetch/)).toBeInTheDocument();
  });

  it('avisa quando não consegue criar o contexto 2D do canvas e não chama a API', async () => {
    mockCanvas(null);
    const fetchMock = mockFetch();
    const { user } = await montarComCamera();

    await user.click(botaoProcessar());

    expect(await screen.findByText(/Não foi possível criar contexto 2D/)).toBeInTheDocument();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('"Nova correção" limpa o resultado e volta ao estado de espera', async () => {
    mockFetch().mockResolvedValue(jsonResponse({ acertos: 5, erros: 0, pontuacao: 30 }));
    const { user } = await montarComCamera();
    await user.click(botaoProcessar());
    await screen.findByText('30.0');

    await user.click(screen.getByRole('button', { name: /nova correção/i }));

    expect(screen.getByText('Aguardando leitura')).toBeInTheDocument();
    await waitFor(() => expect(screen.queryByText('30.0')).not.toBeInTheDocument());
  });

  it('mostra o estado inicial "Aguardando leitura" antes de processar', async () => {
    await montarComCamera();
    expect(screen.getByText('Aguardando leitura')).toBeInTheDocument();
  });
});
